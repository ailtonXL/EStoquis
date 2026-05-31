import functools

from django.http import JsonResponse


def api_login_required(view_func):
    """Returns JSON 401 instead of redirecting for unauthenticated API requests."""
    @functools.wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"detail": "Authentication required.", "code": "not_authenticated"}, status=401)
        if getattr(request.user, "requires_password_change", False):
            return JsonResponse(
                {"detail": "Password change required.", "code": "password_change_required"}, status=428
            )
        if request.user.tenant and not request.user.tenant.is_active:
            return JsonResponse(
                {"detail": "Account is disabled.", "code": "tenant_inactive"}, status=403
            )
        return view_func(request, *args, **kwargs)
    return wrapper
