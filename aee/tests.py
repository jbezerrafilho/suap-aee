from datetime import timedelta

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from .models import PEI, Acompanhamento, Estudante


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("popular_dados", verbosity=0)
        cls.e1 = Estudante.objects.get(matricula="20260000000001")

    def entrar(self, nome):
        self.assertTrue(self.client.login(username=nome, password="prova123"))

    def dados(self, **extra):
        return {"matricula": "20269999999999", "nome": "Teste", "data_nascimento": "2000-01-01",
                "curso": "TADS", "necessidade": "TEA", **extra}


class HU01(Base):
    def test_validacoes(self):
        self.entrar("aee1")
        amanha = timezone.localdate() + timedelta(days=1)
        for extra in ({"matricula": "123"}, {"matricula": self.e1.matricula}, {"data_nascimento": amanha}):
            r = self.client.post("/estudantes/novo/", self.dados(**extra))
            self.assertTrue(r.context["form"].errors, extra)
        self.assertEqual(self.client.post("/estudantes/novo/", self.dados()).status_code, 302)

    def test_lista_paginada_e_inativacao(self):
        self.entrar("aee1")
        page = self.client.get("/estudantes/").context["page"]
        self.assertEqual((page.paginator.count, len(page)), (11, 10))
        self.client.post(f"/estudantes/{self.e1.pk}/inativar/")
        self.e1.refresh_from_db()
        self.assertFalse(self.e1.ativo)

    def test_403_fora_da_equipe(self):
        for nome in ("coord1", "prof1"):
            self.entrar(nome)
            for url in ("/estudantes/", "/estudantes/novo/", f"/estudantes/{self.e1.pk}/editar/"):
                self.assertEqual(self.client.get(url).status_code, 403)
