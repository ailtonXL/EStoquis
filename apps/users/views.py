import json

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from apps.users.services import change_password


@login_required
@require_POST
def change_password_view(request):
    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, ValueError):
        return JsonResponse({"detail": "Invalid JSON.", "code": "invalid_body"}, status=400)

    current_password = payload.get("current_password", "")
    new_password = payload.get("new_password", "")

    if not current_password or not new_password:
        return JsonResponse(
            {"detail": "current_password and new_password are required.", "code": "missing_fields"},
            status=400,
        )

    result = change_password(
        user=request.user,
        current_password=current_password,
        new_password=new_password,
    )

    if not result.success:
        body = {"detail": result.code, "code": result.code}
        if result.errors:
            body["errors"] = result.errors
        return JsonResponse(body, status=400)

    return JsonResponse({"detail": "Password changed successfully.", "code": result.code}, status=200)
