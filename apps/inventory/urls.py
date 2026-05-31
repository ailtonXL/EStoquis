from django.urls import path

from apps.inventory import views

urlpatterns = [
    # healthcheck
    path("health/", views.inventory_healthcheck, name="inventory-health"),

    # páginas HTML
    path("", views.dashboard_page, name="inventory-dashboard"),
    path("items/", views.items_page, name="inventory-items"),
    path("items/<int:item_id>/", views.item_detail_page, name="inventory-item-detail"),

    # API JSON
    path("api/dashboard/", views.api_dashboard, name="api-dashboard"),
    path("api/categories/", views.api_categories, name="api-categories"),
    path("api/suppliers/", views.api_suppliers, name="api-suppliers"),
    path("api/items/", views.api_items, name="api-items"),
    path("api/items/<int:item_id>/", views.api_item_detail, name="api-item-detail"),
    path("api/items/<int:item_id>/movements/", views.api_item_movements, name="api-item-movements"),
]

