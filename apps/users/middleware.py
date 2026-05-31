from django.http import JsonResponse


class RequirePasswordChangeMiddleware:
    """Blocks inventory routes while password change is required."""

    inventory_prefix = "/inventory/"
    exempt_prefixes = {"/auth/change-password/", "/admin/"}

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)

        if user and user.is_authenticated and request.path.startswith(self.inventory_prefix):
            if any(request.path.startswith(prefix) for prefix in self.exempt_prefixes):
                return self.get_response(request)

            if getattr(user, "requires_password_change", False):
                return JsonResponse(
                    {
                        "detail": "Password change required before accessing inventory.",
                        "code": "password_change_required",
                    },
                    status=428,
                )

        return self.get_response(request)
