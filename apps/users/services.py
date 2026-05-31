from dataclasses import dataclass

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

User = get_user_model()


@dataclass(frozen=True)
class LoginResult:
    success: bool
    code: str
    user: User | None = None


@dataclass(frozen=True)
class PasswordChangeResult:
    success: bool
    code: str
    errors: list[str] | None = None


def authenticate_with_saas_guard(*, username: str, password: str) -> LoginResult:
    user = authenticate(username=username, password=password)
    if user is None:
        return LoginResult(success=False, code="invalid_credentials")

    if not user.is_active:
        return LoginResult(success=False, code="user_inactive", user=user)

    if user.tenant and not user.tenant.is_active:
        return LoginResult(success=False, code="tenant_inactive", user=user)

    if user.requires_password_change:
        return LoginResult(success=True, code="password_change_required", user=user)

    return LoginResult(success=True, code="authenticated", user=user)


def change_password(*, user: User, current_password: str, new_password: str) -> PasswordChangeResult:
    if not user.check_password(current_password):
        return PasswordChangeResult(success=False, code="wrong_current_password")

    try:
        validate_password(new_password, user)
    except ValidationError as exc:
        return PasswordChangeResult(success=False, code="password_validation_error", errors=exc.messages)

    user.set_password(new_password)
    user.requires_password_change = False
    user.save(update_fields=["password", "requires_password_change"])
    return PasswordChangeResult(success=True, code="password_changed")
