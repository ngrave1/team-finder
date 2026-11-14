from django.urls import path

from .views import placeholder

app_name = "projects"

urlpatterns = [
    path("list/", placeholder, name="list"),
    path("create-project/", placeholder, name="create"),
    path("favorites/", placeholder, name="favorites"),
    path("<int:pk>/", placeholder, name="detail"),
    path("<int:pk>/edit/", placeholder, name="edit"),
    path("<int:pk>/toggle-favorite/", placeholder, name="toggle_favorite"),
    path("<int:pk>/toggle-participate/", placeholder, name="toggle_participate"),
    path("<int:pk>/complete/", placeholder, name="complete"),
]
