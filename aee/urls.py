from django.contrib.auth import views as auth
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("entrar/", auth.LoginView.as_view(), name="login"),
    path("sair/", auth.LogoutView.as_view(), name="logout"),
    path("estudantes/", views.estudante_lista, name="estudante_lista"),
    path("estudantes/novo/", views.estudante_form, name="estudante_novo"),
    path("estudantes/<int:pk>/editar/", views.estudante_form, name="estudante_editar"),
    path("estudantes/<int:pk>/inativar/", views.estudante_inativar, name="estudante_inativar"),
]
