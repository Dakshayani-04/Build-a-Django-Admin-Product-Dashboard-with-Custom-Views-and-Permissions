from decimal import Decimal

from django.contrib import admin, messages
from django.db import transaction
from django.db.models import DecimalField, ExpressionWrapper, F, Sum
from django.shortcuts import render
from django.urls import path
from django.utils.html import format_html

from .models import Product, StockAudit


class StockAuditInline(admin.TabularInline):
    model = StockAudit
    extra = 0
    can_delete = False
    fields = ("delta", "reason", "performed_by", "created_at")
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return True

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("performed_by", "product")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    inlines = [StockAuditInline]
    list_display = ("name", "sku", "price", "stock", "category", "low_stock_warning")
    list_filter = ("category",)
    search_fields = ("name", "sku")
    list_editable = ("stock",)
    actions = ["mark_clearance"]

    @admin.display(description="Stock Status")
    def low_stock_warning(self, obj):
        if obj.stock < 10:
            color = "red"
            text = "Low Stock"
        elif obj.stock <= 50:
            color = "orange"
            text = "Acceptable"
        else:
            color = "green"
            text = "Good"
        return format_html('<span style="color: {};">{}</span>', color, text)

    @admin.action(description="Mark selected products for clearance (50%% off)")
    def mark_clearance(self, request, queryset):
        try:
            with transaction.atomic():
                for product in queryset.select_for_update():
                    original_price = product.price
                    product.price = (product.price * Decimal("0.50")).quantize(Decimal("0.01"))
                    product.save(update_fields=["price"])
                    StockAudit.objects.create(
                        product=product,
                        delta=0,
                        reason=f"Price marked for clearance from {original_price}.",
                        performed_by=request.user,
                    )
            self.message_user(
                request,
                f"{queryset.count()} products were successfully marked for clearance.",
                messages.SUCCESS,
            )
        except Exception as exc:  # pragma: no cover - admin surface only
            self.message_user(request, f"An error occurred: {exc}", messages.ERROR)

    def _can_manage_product(self, request, obj):
        if request.user.is_superuser:
            return True
        profile = getattr(request.user, "profile", None)
        if not profile or not profile.managed_category:
            return False
        return obj.category == profile.managed_category

    def has_module_permission(self, request):
        return request.user.is_active and request.user.is_staff

    def has_view_permission(self, request, obj=None):
        if request.user.is_superuser:
            return True
        if obj is None:
            return request.user.is_active and request.user.is_staff
        return self._can_manage_product(request, obj)

    def has_change_permission(self, request, obj=None):
        if request.user.is_superuser:
            return True
        if obj is None:
            return request.user.is_active and request.user.is_staff
        return self._can_manage_product(request, obj)

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path("dashboard/", self.admin_site.admin_view(self.dashboard_view), name="inventory-dashboard"),
        ]
        return custom_urls + urls

    def dashboard_view(self, request):
        total_value = Product.objects.aggregate(
            total_value=Sum(
                ExpressionWrapper(
                    F("price") * F("stock"),
                    output_field=DecimalField(max_digits=20, decimal_places=2),
                )
            )
        )["total_value"] or Decimal("0.00")
        low_stock_products = Product.objects.filter(stock__lt=10).order_by("stock", "id")[:5]
        context = dict(
            self.admin_site.each_context(request),
            total_value=total_value,
            low_stock_products=low_stock_products,
        )
        return render(request, "admin/inventory/dashboard.html", context)


@admin.register(StockAudit)
class StockAuditAdmin(admin.ModelAdmin):
    list_display = ("product", "delta", "reason", "performed_by", "created_at")
    list_select_related = ("product", "performed_by")


def inventory_dashboard_view(request):
    """Module-level view so we can expose dashboard at /admin/inventory/dashboard/."""
    total_value = Product.objects.aggregate(
        total_value=Sum(
            ExpressionWrapper(
                F("price") * F("stock"),
                output_field=DecimalField(max_digits=20, decimal_places=2),
            )
        )
    )["total_value"] or Decimal("0.00")
    low_stock_products = Product.objects.filter(stock__lt=10).order_by("stock", "id")[:5]
    context = dict(
        admin.site.each_context(request),
        total_value=total_value,
        low_stock_products=low_stock_products,
    )
    return render(request, "admin/inventory/dashboard.html", context)
