from unittest.mock import patch

import pytest

from apps.inventory.models import StockItem, StockMovement
from apps.inventory.services import NegativeStockError, register_stock_entry, register_stock_exit
from apps.tenants.models import Tenant


pytestmark = pytest.mark.django_db


def test_stock_entry_increases_balance_and_creates_movement():
    tenant = Tenant.objects.create(name="Estoque One", slug="estoque-one", is_active=True)
    item = StockItem.objects.create(tenant=tenant, sku="SKU-1", name="Produto A", quantity=10)

    updated_item = register_stock_entry(item_id=item.id, quantity=5)

    assert updated_item.quantity == 15
    assert StockMovement.objects.filter(item=item, movement_type=StockMovement.ENTRY, quantity=5).exists()


def test_stock_exit_rejects_negative_inventory():
    tenant = Tenant.objects.create(name="Estoque Two", slug="estoque-two", is_active=True)
    item = StockItem.objects.create(tenant=tenant, sku="SKU-2", name="Produto B", quantity=3)

    with pytest.raises(NegativeStockError):
        register_stock_exit(item_id=item.id, quantity=5)

    item.refresh_from_db()
    assert item.quantity == 3


def test_stock_service_uses_select_for_update_on_concurrent_sensitive_paths():
    tenant = Tenant.objects.create(name="Estoque Three", slug="estoque-three", is_active=True)
    item = StockItem.objects.create(tenant=tenant, sku="SKU-3", name="Produto C", quantity=20)

    with patch("apps.inventory.services.StockItem.objects.select_for_update") as select_lock:
        select_lock.return_value.get.return_value = item

        register_stock_entry(item_id=item.id, quantity=2)
        register_stock_exit(item_id=item.id, quantity=1)

        assert select_lock.call_count == 2
