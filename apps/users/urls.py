from django.urls import path

from apps.users.views import change_password_view

urlpatterns = [
    path("change-password/", change_password_view, name="auth-change-password"),
]
