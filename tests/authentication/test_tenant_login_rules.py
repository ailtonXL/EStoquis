import pytest

from apps.tenants.models import Tenant
from apps.users.services import authenticate_with_saas_guard


pytestmark = pytest.mark.django_db


def test_login_rejected_when_tenant_is_inactive(django_user_model):
    tenant = Tenant.objects.create(name="Acme Ltda", slug="acme", is_active=False)
    user = django_user_model.objects.create_user(
        username="joao",
        password="Senha@123",
        tenant=tenant,
        is_active=True,
        requires_password_change=False,
    )

    result = authenticate_with_saas_guard(username="joao", password="Senha@123")

    assert result.success is False
    assert result.code == "tenant_inactive"
    assert result.user == user


def test_login_allowed_when_tenant_and_user_are_active(django_user_model):
    tenant = Tenant.objects.create(name="Beta SA", slug="beta", is_active=True)
    user = django_user_model.objects.create_user(
        username="maria",
        password="Senha@123",
        tenant=tenant,
        is_active=True,
        requires_password_change=False,
    )

    result = authenticate_with_saas_guard(username="maria", password="Senha@123")

    assert result.success is True
    assert result.code == "authenticated"
    assert result.user == user
