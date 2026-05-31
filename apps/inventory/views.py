import json

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_http_methods, require_POST

from apps.inventory import services
from apps.inventory.services import ItemNotFoundError, NegativeStockError
from apps.users.decorators import api_login_required


# ─── healthcheck (público) ────────────────────────────────────────────────────

def inventory_healthcheck(_request):
    return JsonResponse({"status": "ok"}, status=200)


# ─── helpers ─────────────────────────────────────────────────────────────────

def _tenant_id(request) -> int:
    return request.user.tenant_id


def _json_body(request) -> dict:
    try:
        return json.loads(request.body)
    except (json.JSONDecodeError, ValueError):
        return {}


# ─── PÁGINAS HTML ─────────────────────────────────────────────────────────────

@api_login_required
def dashboard_page(request):
    stats = services.get_dashboard_stats(tenant_id=_tenant_id(request))
    return render(request, "inventory/dashboard.html", {"stats": stats})


@api_login_required
def items_page(request):
    items = services.list_items(tenant_id=_tenant_id(request))
    categories = services.list_categories(tenant_id=_tenant_id(request))
    suppliers = services.list_suppliers(tenant_id=_tenant_id(request))
    return render(request, "inventory/items.html", {
        "items": items,
        "categories": categories,
        "suppliers": suppliers,
    })


@api_login_required
def item_detail_page(request, item_id: int):
    try:
        item = services.get_item(tenant_id=_tenant_id(request), item_id=item_id)
        movements = services.list_movements(tenant_id=_tenant_id(request), item_id=item_id)
    except ItemNotFoundError:
        return render(request, "inventory/404.html", status=404)
    return render(request, "inventory/item_detail.html", {"item": item, "movements": movements})


# ─── API: dashboard ───────────────────────────────────────────────────────────

@api_login_required
def api_dashboard(request):
    return JsonResponse(services.get_dashboard_stats(tenant_id=_tenant_id(request)))


# ─── API: categories ─────────────────────────────────────────────────────────

@api_login_required
@require_http_methods(["GET", "POST"])
def api_categories(request):
    if request.method == "GET":
        return JsonResponse(services.list_categories(tenant_id=_tenant_id(request)), safe=False)
    data = _json_body(request)
    name = data.get("name", "").strip()
    if not name:
        return JsonResponse({"detail": "name is required.", "code": "missing_fields"}, status=400)
    cat = services.create_category(
        tenant_id=_tenant_id(request), name=name, description=data.get("description", "")
    )
    return JsonResponse({"id": cat.id, "name": cat.name, "description": cat.description}, status=201)


# ─── API: suppliers ───────────────────────────────────────────────────────────

@api_login_required
@require_http_methods(["GET", "POST"])
def api_suppliers(request):
    if request.method == "GET":
        return JsonResponse(services.list_suppliers(tenant_id=_tenant_id(request)), safe=False)
    data = _json_body(request)
    name = data.get("name", "").strip()
    if not name:
        return JsonResponse({"detail": "name is required.", "code": "missing_fields"}, status=400)
    sup = services.create_supplier(
        tenant_id=_tenant_id(request),
        name=name,
        email=data.get("email", ""),
        phone=data.get("phone", ""),
    )
    return JsonResponse({"id": sup.id, "name": sup.name, "email": sup.email, "phone": sup.phone}, status=201)


# ─── API: items ───────────────────────────────────────────────────────────────

@api_login_required
@require_http_methods(["GET", "POST"])
def api_items(request):
    tid = _tenant_id(request)
    if request.method == "GET":
        active_only = request.GET.get("active_only", "true").lower() != "false"
        return JsonResponse(services.list_items(tenant_id=tid, active_only=active_only), safe=False)

    data = _json_body(request)
    sku = data.get("sku", "").strip()
    name = data.get("name", "").strip()
    if not sku or not name:
        return JsonResponse({"detail": "sku and name are required.", "code": "missing_fields"}, status=400)

    item = services.create_item(
        tenant_id=tid,
        sku=sku,
        name=name,
        description=data.get("description", ""),
        quantity=int(data.get("quantity", 0)),
        min_quantity=int(data.get("min_quantity", 0)),
        unit_price=data.get("unit_price"),
        category_id=data.get("category_id"),
        supplier_id=data.get("supplier_id"),
    )
    return JsonResponse(item, status=201)


@api_login_required
@require_http_methods(["GET", "PUT", "DELETE"])
def api_item_detail(request, item_id: int):
    tid = _tenant_id(request)
    try:
        if request.method == "GET":
            return JsonResponse(services.get_item(tenant_id=tid, item_id=item_id))

        if request.method == "DELETE":
            services.delete_item(tenant_id=tid, item_id=item_id)
            return JsonResponse({"detail": "Item deactivated."}, status=200)

        data = _json_body(request)
        return JsonResponse(services.update_item(tenant_id=tid, item_id=item_id, **data))
    except ItemNotFoundError:
        return JsonResponse({"detail": "Item not found.", "code": "not_found"}, status=404)


# ─── API: movements ───────────────────────────────────────────────────────────

@api_login_required
@require_http_methods(["GET", "POST"])
def api_item_movements(request, item_id: int):
    tid = _tenant_id(request)
    try:
        if request.method == "GET":
            return JsonResponse(services.list_movements(tenant_id=tid, item_id=item_id), safe=False)

        data = _json_body(request)
        movement_type = data.get("movement_type", "").upper()
        qty = int(data.get("quantity", 0))
        note = data.get("note", "")

        if movement_type not in ("ENTRY", "EXIT"):
            return JsonResponse({"detail": "movement_type must be ENTRY or EXIT.", "code": "invalid_type"}, status=400)
        if qty <= 0:
            return JsonResponse({"detail": "quantity must be positive.", "code": "invalid_quantity"}, status=400)

        if movement_type == "ENTRY":
            item = services.register_stock_entry(item_id=item_id, quantity=qty, note=note)
        else:
            item = services.register_stock_exit(item_id=item_id, quantity=qty, note=note)

        return JsonResponse({"detail": "Movement registered.", "new_quantity": item.quantity}, status=201)

    except ItemNotFoundError:
        return JsonResponse({"detail": "Item not found.", "code": "not_found"}, status=404)
    except NegativeStockError:
        return JsonResponse({"detail": "Insufficient stock.", "code": "negative_stock"}, status=400)

