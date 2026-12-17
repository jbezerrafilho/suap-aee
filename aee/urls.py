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

urlpatterns += [
    path("peis/", views.pei_lista, name="pei_lista"),
    path("estudantes/<int:estudante_pk>/pei/novo/", views.pei_novo, name="pei_novo"),
    path("peis/<int:pk>/", views.pei_detalhe, name="pei_detalhe"),
    path("peis/<int:pk>/editar/", views.pei_editar, name="pei_editar"),
    path("peis/<int:pk>/transicao/", views.pei_transicao, name="pei_transicao"),
    path("peis/<int:pk>/nova-versao/", views.pei_nova_versao, name="pei_nova_versao"),
]

urlpatterns += [
    path("estudantes/<int:pk>/", views.estudante_detalhe, name="estudante_detalhe"),
    path("estudantes/<int:estudante_pk>/acompanhamentos/novo/", views.acompanhamento_novo, name="acompanhamento_novo"),
]

urlpatterns += [path("painel/", views.painel, name="painel")]
