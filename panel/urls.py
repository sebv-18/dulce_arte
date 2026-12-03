from django.urls import path
from . import views

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("panel/", views.admin_panel, name="admin_panel"),
    path("registro/", views.registro, name="registro"),
    path("login/", views.iniciar_sesion, name="login"),
    path("logout/", views.cerrar_sesion, name="logout"),
    path("api/auth/me/", views.auth_me, name="auth_me"),
]
