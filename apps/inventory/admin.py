from django.contrib import admin

from apps.inventory.models import Category, StockItem, StockMovement, Supplier


class StockMovementInline(admin.TabularInline):
    model = StockMovement
    extra = 0
    readonly_fields = ("movement_type", "quantity", "note", "created_at")
    can_delete = False


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "tenant", "description")
    list_filter = ("tenant",)
    search_fields = ("name",)


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ("name", "tenant", "email", "phone", "is_active")
    list_filter = ("tenant", "is_active")
    search_fields = ("name", "email")


@admin.register(StockItem)
class StockItemAdmin(admin.ModelAdmin):
    list_display = ("sku", "name", "tenant", "category", "quantity", "min_quantity", "unit_price", "is_active")
    list_filter = ("tenant", "category", "is_active")
    search_fields = ("sku", "name")
    readonly_fields = ("updated_at",)
    inlines = [StockMovementInline]


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ("item", "movement_type", "quantity", "note", "created_at")
    list_filter = ("movement_type", "item__tenant")
    search_fields = ("item__sku", "item__name", "note")
    readonly_fields = ("created_at",)
