from django.contrib import admin
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import path

import inventory.admin as inventory_admin


def health_view(request):
    return JsonResponse({"status": "ok"})


def root_view(request):
    return redirect("admin:index")


urlpatterns = [
    path("health/", health_view, name="health"),
    path("admin/inventory/dashboard/", admin.site.admin_view(inventory_admin.inventory_dashboard_view), name="inventory-dashboard"),
    path("admin/", admin.site.urls),
    path("", root_view, name="root"),
]
