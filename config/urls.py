from django.contrib import admin
from django.shortcuts import render
from django.urls import include, path


def api_root(request):
    return render(request, "index.html")


urlpatterns = [
    path("", api_root, name="api-root"),
    path("admin/", admin.site.urls),
    path("auth/", include("apps.users.urls")),
    path("inventory/", include("apps.inventory.urls")),
]
