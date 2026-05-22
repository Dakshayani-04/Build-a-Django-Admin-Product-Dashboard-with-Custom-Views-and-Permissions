import os
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from inventory.models import Product, Profile, StockAudit


class Command(BaseCommand):
    help = "Seed the inventory database with users, profiles, products, and audit logs."

    def handle(self, *args, **options):
        user_model = get_user_model()
        self._seed_users(user_model)
        self._seed_products_and_audits()
        self.stdout.write(self.style.SUCCESS("Inventory data seeded successfully."))

    def _upsert_user(self, user_model, username, password, email, *, is_staff=False, is_superuser=False):
        user, created = user_model.objects.get_or_create(
            username=username,
            defaults={
                "email": email,
                "is_staff": is_staff,
                "is_superuser": is_superuser,
            },
        )
        changed = created
        if user.email != email:
            user.email = email
            changed = True
        if user.is_staff != is_staff:
            user.is_staff = is_staff
            changed = True
        if user.is_superuser != is_superuser:
            user.is_superuser = is_superuser
            changed = True
        if not user.check_password(password):
            user.set_password(password)
            changed = True
        if changed:
            user.save()
        return user

    def _seed_users(self, user_model):
        self.superuser = self._upsert_user(
            user_model,
            os.getenv("DJANGO_SUPERUSER_USERNAME", "superuser"),
            os.getenv("DJANGO_SUPERUSER_PASSWORD", "superuser123"),
            os.getenv("DJANGO_SUPERUSER_EMAIL", "superuser@example.com"),
            is_staff=True,
            is_superuser=True,
        )
        self.electronics_staff = self._upsert_user(
            user_model,
            os.getenv("ELECTRONICS_STAFF_USERNAME", "electronics_staff"),
            os.getenv("ELECTRONICS_STAFF_PASSWORD", "electronics123"),
            "electronics_staff@example.com",
            is_staff=True,
            is_superuser=False,
        )
        self.books_staff = self._upsert_user(
            user_model,
            os.getenv("BOOKS_STAFF_USERNAME", "books_staff"),
            os.getenv("BOOKS_STAFF_PASSWORD", "books123"),
            "books_staff@example.com",
            is_staff=True,
            is_superuser=False,
        )

        Profile.objects.update_or_create(user=self.electronics_staff, defaults={"managed_category": "Electronics"})
        Profile.objects.update_or_create(user=self.books_staff, defaults={"managed_category": "Books"})
        Profile.objects.update_or_create(user=self.superuser, defaults={"managed_category": None})

    @transaction.atomic
    def _seed_products_and_audits(self):
        categories = ["Electronics", "Books", "Apparel", "Home"]
        stock_cycle = [3, 7, 12, 24, 51, 80]
        created_products = []

        for category_index, category in enumerate(categories):
            prefix = category[:3].upper()
            for index in range(1, 26):
                stock = stock_cycle[(index + category_index) % len(stock_cycle)]
                price = (Decimal("14.99") + Decimal(category_index * 5) + Decimal(index)).quantize(Decimal("0.01"))
                product, _ = Product.objects.update_or_create(
                    sku=f"{prefix}-{index:03d}",
                    defaults={
                        "name": f"{category} Product {index}",
                        "price": price,
                        "stock": stock,
                        "category": category,
                    },
                )
                created_products.append(product)

        for product in [p for p in created_products if p.category in {"Electronics", "Books"}][:2]:
            if not product.audit_logs.exists():
                StockAudit.objects.create(
                    product=product,
                    delta=10,
                    reason="Initial stock adjustment during seeding.",
                    performed_by=self.superuser,
                )
                StockAudit.objects.create(
                    product=product,
                    delta=-2,
                    reason="Manual correction during seeding.",
                    performed_by=self.superuser,
                )
