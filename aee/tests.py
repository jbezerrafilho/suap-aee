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


class HU02(Base):
    def criar(self):
        self.entrar("aee1")
        dados = {"periodo": "2026.2", "objetivos": "o", "adaptacoes": "a"}
        self.client.post(f"/estudantes/{self.e1.pk}/pei/novo/", dados)
        r = self.client.post(f"/estudantes/{self.e1.pk}/pei/novo/", dados)
        self.assertTrue(r.context["form"].errors)
        return PEI.objects.get()

    def mudar(self, pei, usuario, situacao, **extra):
        self.entrar(usuario)
        r = self.client.post(f"/peis/{pei.pk}/transicao/", {"situacao": situacao, **extra})
        pei.refresh_from_db()
        return r.status_code

    def test_fluxo_completo(self):
        pei = self.criar()
        self.assertEqual((pei.situacao, pei.versao), ("RASCUNHO", 1))
        self.assertEqual(self.client.get(f"/peis/{pei.pk}/transicao/").status_code, 405)
        self.assertEqual(self.mudar(pei, "coord1", "APROVADO"), 400)
        self.assertEqual(self.mudar(pei, "coord1", "EM_ANALISE"), 403)
        self.mudar(pei, "aee1", "EM_ANALISE")
        self.assertEqual(self.mudar(pei, "aee1", "APROVADO"), 403)
        self.assertEqual(self.mudar(pei, "coord1", "DEVOLVIDO", justificativa=" "), 400)
        self.mudar(pei, "coord1", "DEVOLVIDO", justificativa="Revisar")
        self.mudar(pei, "aee1", "EM_ANALISE")
        self.mudar(pei, "coord1", "APROVADO")
        self.assertEqual(pei.situacao, "APROVADO")
        self.assertEqual(pei.historico.count(), 4)
        self.entrar("aee1")
        self.assertEqual(self.client.get(f"/peis/{pei.pk}/editar/").status_code, 403)
        self.client.post(f"/peis/{pei.pk}/nova-versao/")
        self.assertEqual(
            list(PEI.objects.order_by("versao").values_list("versao", "situacao")),
            [(1, "APROVADO"), (2, "RASCUNHO")],
        )
