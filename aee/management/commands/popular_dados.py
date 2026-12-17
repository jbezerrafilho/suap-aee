from datetime import date, timedelta

from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from aee.models import Acompanhamento, Estudante

USUARIOS = {"aee1": "equipe_aee", "coord1": "coordenacao_aee", "prof1": "docente", "prof2": "docente"}
NOMES = ["Ana", "Bruno", "Carla", "Davi", "Elisa", "Fábio", "Gabi", "Heitor", "Iara", "João", "Lia", "Mário"]


class Command(BaseCommand):
    help = "Cria grupos, usuários e dados fictícios (pode ser executado várias vezes)."

    @transaction.atomic
    def handle(self, *args, **options):
        usuarios = {}
        for nome, grupo in USUARIOS.items():
            usuario, _ = User.objects.get_or_create(username=nome)
            usuario.set_password("prova123")
            usuario.save()
            usuario.groups.set([Group.objects.get_or_create(name=grupo)[0]])
            usuarios[nome] = usuario

        necessidades = Estudante.Necessidade.values
        for i, nome in enumerate(NOMES):
            estudante, novo = Estudante.objects.get_or_create(
                matricula=f"2026{i + 1:010d}",
                defaults={
                    "nome": f"{nome} Fictício", "data_nascimento": date(2007, 1, i + 1),
                    "curso": "Informática para Internet",
                    "necessidade": necessidades[i % len(necessidades)],
                    "ativo": i != 4,
                },
            )
            estudante.docentes.set([usuarios["prof1" if i == 0 else "prof2"]])
            if novo and i < 6:
                for dias in (30, 2):
                    Acompanhamento.objects.create(
                        estudante=estudante, autor=usuarios["aee1"],
                        data=timezone.localdate() - timedelta(days=dias + i),
                        orientacao_pedagogica=f"Orientação fictícia de {dias + i} dias atrás.",
                        observacao_sigilosa=f"SIGILO-{i}-{dias}",
                    )
        self.stdout.write(self.style.SUCCESS("Dados fictícios prontos."))
