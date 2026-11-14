from django.urls import path

from .views import placeholder

app_name = "users"

urlpatterns = [
    path("register/", placeholder, name="register"),
    path("login/", placeholder, name="login"),
    path("logout/", placeholder, name="logout"),
    path("list/", placeholder, name="list"),
    path("edit-profile/", placeholder, name="edit_profile"),
    path("change-password/", placeholder, name="change_password"),
    path("<int:pk>/", placeholder, name="detail"),
]
