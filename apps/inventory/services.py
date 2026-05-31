from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from django.db import transaction
from django.db.models import QuerySet, Sum

from apps.inventory.models import Category, StockItem, StockMovement, Supplier


class NegativeStockError(Exception):
    pass


class ItemNotFoundError(Exception):
    pass


# ─── helpers ────────────────────────────────────────────────────────────────

def _item_to_dict(item: StockItem) -> dict[str, Any]:
    return {
        "id": item.id,
        "sku": item.sku,
        "name": item.name,
        "description": item.description,
        "quantity": item.quantity,
        "min_quantity": item.min_quantity,
        "unit_price": str(item.unit_price) if item.unit_price is not None else None,
        "is_active": item.is_active,
        "is_low_stock": item.is_low_stock,
        "category": {"id": item.category_id, "name": item.category.name} if item.category else None,
        "supplier": {"id": item.supplier_id, "name": item.supplier.name} if item.supplier else None,
        "updated_at": item.updated_at.isoformat(),
    }


def _movement_to_dict(m: StockMovement) -> dict[str, Any]:
    return {
        "id": m.id,
        "movement_type": m.movement_type,
        "quantity": m.quantity,
        "note": m.note,
        "created_at": m.created_at.isoformat(),
    }


# ─── category ───────────────────────────────────────────────────────────────

def list_categories(*, tenant_id: int) -> list[dict]:
    return list(
        Category.objects.filter(tenant_id=tenant_id).values("id", "name", "description")
    )


def create_category(*, tenant_id: int, name: str, description: str = "") -> Category:
    return Category.objects.create(tenant_id=tenant_id, name=name, description=description)


# ─── supplier ────────────────────────────────────────────────────────────────

def list_suppliers(*, tenant_id: int) -> list[dict]:
    return list(
        Supplier.objects.filter(tenant_id=tenant_id, is_active=True).values(
            "id", "name", "email", "phone", "is_active"
        )
    )


def create_supplier(*, tenant_id: int, name: str, email: str = "", phone: str = "") -> Supplier:
    return Supplier.objects.create(tenant_id=tenant_id, name=name, email=email, phone=phone)


# ─── stock items ─────────────────────────────────────────────────────────────

def list_items(*, tenant_id: int, active_only: bool = True) -> list[dict]:
    qs: QuerySet[StockItem] = StockItem.objects.select_related("category", "supplier").filter(
        tenant_id=tenant_id
    )
    if active_only:
        qs = qs.filter(is_active=True)
    return [_item_to_dict(item) for item in qs]


def get_item(*, tenant_id: int, item_id: int) -> dict:
    try:
        item = StockItem.objects.select_related("category", "supplier").get(
            id=item_id, tenant_id=tenant_id
        )
    except StockItem.DoesNotExist:
        raise ItemNotFoundError(item_id)
    return _item_to_dict(item)


def create_item(
    *,
    tenant_id: int,
    sku: str,
    name: str,
    description: str = "",
    quantity: int = 0,
    min_quantity: int = 0,
    unit_price: Decimal | None = None,
    category_id: int | None = None,
    supplier_id: int | None = None,
) -> dict:
    item = StockItem.objects.create(
        tenant_id=tenant_id,
        sku=sku,
        name=name,
        description=description,
        quantity=quantity,
        min_quantity=min_quantity,
        unit_price=unit_price,
        category_id=category_id,
        supplier_id=supplier_id,
    )
    return _item_to_dict(item)


def update_item(*, tenant_id: int, item_id: int, **kwargs: Any) -> dict:
    allowed = {"name", "description", "min_quantity", "unit_price", "category_id", "supplier_id", "is_active"}
    fields = {k: v for k, v in kwargs.items() if k in allowed}
    updated = StockItem.objects.filter(id=item_id, tenant_id=tenant_id).update(**fields)
    if not updated:
        raise ItemNotFoundError(item_id)
    return get_item(tenant_id=tenant_id, item_id=item_id)


def delete_item(*, tenant_id: int, item_id: int) -> None:
    updated = StockItem.objects.filter(id=item_id, tenant_id=tenant_id).update(is_active=False)
    if not updated:
        raise ItemNotFoundError(item_id)


# ─── movements ───────────────────────────────────────────────────────────────

def register_stock_entry(*, item_id: int, quantity: int, note: str = "") -> StockItem:
    with transaction.atomic():
        item = StockItem.objects.select_for_update().get(id=item_id)
        item.quantity += quantity
        item.save(update_fields=["quantity", "updated_at"])
        StockMovement.objects.create(
            item=item, movement_type=StockMovement.ENTRY, quantity=quantity, note=note
        )
        return item


def register_stock_exit(*, item_id: int, quantity: int, note: str = "") -> StockItem:
    with transaction.atomic():
        item = StockItem.objects.select_for_update().get(id=item_id)
        if item.quantity - quantity < 0:
            raise NegativeStockError("negative_stock_not_allowed")
        item.quantity -= quantity
        item.save(update_fields=["quantity", "updated_at"])
        StockMovement.objects.create(
            item=item, movement_type=StockMovement.EXIT, quantity=quantity, note=note
        )
        return item


def list_movements(*, tenant_id: int, item_id: int, limit: int = 50) -> list[dict]:
    try:
        item = StockItem.objects.get(id=item_id, tenant_id=tenant_id)
    except StockItem.DoesNotExist:
        raise ItemNotFoundError(item_id)
    movements = item.movements.all()[:limit]
    return [_movement_to_dict(m) for m in movements]


# ─── dashboard ───────────────────────────────────────────────────────────────

def get_dashboard_stats(*, tenant_id: int) -> dict[str, Any]:
    items = StockItem.objects.filter(tenant_id=tenant_id, is_active=True)
    total_items = items.count()
    low_stock_items = [i for i in items if i.is_low_stock]
    total_value = items.aggregate(
        val=Sum("quantity")
    )["val"] or 0

    recent_movements = StockMovement.objects.filter(
        item__tenant_id=tenant_id
    ).select_related("item").order_by("-created_at")[:10]

    return {
        "total_items": total_items,
        "low_stock_count": len(low_stock_items),
        "total_quantity": total_value,
        "recent_movements": [
            {**_movement_to_dict(m), "item_name": m.item.name, "item_sku": m.item.sku}
            for m in recent_movements
        ],
    }

