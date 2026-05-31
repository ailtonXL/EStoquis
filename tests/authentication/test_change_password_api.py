import json

import pytest

from apps.tenants.models import Tenant
from apps.users.services import authenticate_with_saas_guard


pytestmark = pytest.mark.django_db


@pytest.fixture
def active_tenant():
    return Tenant.objects.create(name="Zeta SA", slug="zeta", is_active=True)


@pytest.fixture
def first_access_user(django_user_model, active_tenant):
    return django_user_model.objects.create_user(
        username="usuario_primeiro",
        password="Provisoria@1",
        tenant=active_tenant,
        is_active=True,
        requires_password_change=True,
    )


class TestChangePasswordEndpoint:
    def test_returns_200_and_clears_flag_on_success(self, client, first_access_user):
        client.force_login(first_access_user)
        response = client.post(
            "/auth/change-password/",
            data=json.dumps({"current_password": "Provisoria@1", "new_password": "NovaSenhaForte@99"}),
            content_type="application/json",
        )

        assert response.status_code == 200
        assert response.json()["code"] == "password_changed"

        first_access_user.refresh_from_db()
        assert first_access_user.requires_password_change is False

    def test_subsequent_login_returns_authenticated_after_change(self, client, first_access_user):
        client.force_login(first_access_user)
        client.post(
            "/auth/change-password/",
            data=json.dumps({"current_password": "Provisoria@1", "new_password": "NovaSenhaForte@99"}),
            content_type="application/json",
        )

        result = authenticate_with_saas_guard(username="usuario_primeiro", password="NovaSenhaForte@99")

        assert result.success is True
        assert result.code == "authenticated"

    def test_inventory_accessible_after_password_change(self, client, first_access_user):
        client.force_login(first_access_user)
        client.post(
            "/auth/change-password/",
            data=json.dumps({"current_password": "Provisoria@1", "new_password": "NovaSenhaForte@99"}),
            content_type="application/json",
        )

        first_access_user.refresh_from_db()
        client.force_login(first_access_user)

        response = client.get("/inventory/health/")
        assert response.status_code == 200

    def test_returns_400_for_wrong_current_password(self, client, first_access_user):
        client.force_login(first_access_user)
        response = client.post(
            "/auth/change-password/",
            data=json.dumps({"current_password": "SenhaErrada!", "new_password": "NovaSenhaForte@99"}),
            content_type="application/json",
        )

        assert response.status_code == 400
        assert response.json()["code"] == "wrong_current_password"

        first_access_user.refresh_from_db()
        assert first_access_user.requires_password_change is True

    def test_returns_400_for_weak_new_password(self, client, first_access_user):
        client.force_login(first_access_user)
        response = client.post(
            "/auth/change-password/",
            data=json.dumps({"current_password": "Provisoria@1", "new_password": "123"}),
            content_type="application/json",
        )

        assert response.status_code == 400
        assert response.json()["code"] == "password_validation_error"
        assert "errors" in response.json()

    def test_returns_400_for_missing_fields(self, client, first_access_user):
        client.force_login(first_access_user)
        response = client.post(
            "/auth/change-password/",
            data=json.dumps({"current_password": "Provisoria@1"}),
            content_type="application/json",
        )

        assert response.status_code == 400
        assert response.json()["code"] == "missing_fields"

    def test_unauthenticated_request_is_rejected(self, client):
        response = client.post(
            "/auth/change-password/",
            data=json.dumps({"current_password": "abc", "new_password": "xyz"}),
            content_type="application/json",
        )

        assert response.status_code == 302
