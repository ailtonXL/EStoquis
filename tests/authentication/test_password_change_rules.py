import pytest

from apps.tenants.models import Tenant
from apps.users.services import authenticate_with_saas_guard


pytestmark = pytest.mark.django_db


def test_first_login_requires_password_change(django_user_model, client):
    tenant = Tenant.objects.create(name="Gamma SA", slug="gamma", is_active=True)
    user = django_user_model.objects.create_user(
        username="primeiro_acesso",
        password="Senha@123",
        tenant=tenant,
        is_active=True,
        requires_password_change=True,
    )

    result = authenticate_with_saas_guard(username="primeiro_acesso", password="Senha@123")

    assert result.success is True
    assert result.code == "password_change_required"

    client.force_login(user)
    response = client.get("/inventory/health/")

    assert response.status_code == 428
    assert response.json()["code"] == "password_change_required"


def test_password_change_allows_full_access_after_update(django_user_model, client):
    tenant = Tenant.objects.create(name="Delta SA", slug="delta", is_active=True)
    user = django_user_model.objects.create_user(
        username="ana",
        password="Senha@123",
        tenant=tenant,
        is_active=True,
        requires_password_change=True,
    )

    user.set_password("NovaSenha@456")
    user.requires_password_change = False
    user.save(update_fields=["password", "requires_password_change"])

    result = authenticate_with_saas_guard(username="ana", password="NovaSenha@456")

    assert result.success is True
    assert result.code == "authenticated"

    client.force_login(user)
    response = client.get("/inventory/health/")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
