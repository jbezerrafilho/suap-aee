from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone

User = settings.AUTH_USER_MODEL


def nao_futura(valor):
    if valor > timezone.localdate():
        raise ValidationError("A data não pode ser futura.")


class Estudante(models.Model):
    class Necessidade(models.TextChoices):
        VISUAL = "VISUAL", "Deficiência visual"
        AUDITIVA = "AUDITIVA", "Deficiência auditiva"
        FISICA = "FISICA", "Deficiência física"
        INTELECTUAL = "INTELECTUAL", "Deficiência intelectual"
        TEA = "TEA", "Transtorno do espectro autista"
        TDAH = "TDAH", "TDAH"
        OUTRA = "OUTRA", "Outra"

    matricula = models.CharField(
        "matrícula", max_length=14, unique=True,
        validators=[RegexValidator(r"^[0-9]{14}\Z", "A matrícula deve ter exatamente 14 dígitos.")],
        error_messages={"unique": "Já existe um estudante com esta matrícula."},
    )
    nome = models.CharField(max_length=150)
    data_nascimento = models.DateField("data de nascimento", validators=[nao_futura])
    curso = models.CharField(max_length=100)
    necessidade = models.CharField(max_length=20, choices=Necessidade.choices)
    ativo = models.BooleanField(default=True)
    docentes = models.ManyToManyField(User, blank=True, related_name="estudantes")

    class Meta:
        ordering = ["nome", "pk"]

    def __str__(self):
        return self.nome


class PEI(models.Model):
    class Situacao(models.TextChoices):
        RASCUNHO = "RASCUNHO", "Rascunho"
        EM_ANALISE = "EM_ANALISE", "Em análise"
        APROVADO = "APROVADO", "Aprovado"
        DEVOLVIDO = "DEVOLVIDO", "Devolvido"

    estudante = models.ForeignKey(Estudante, on_delete=models.PROTECT, related_name="peis")
    periodo = models.CharField(
        "período", max_length=6,
        validators=[RegexValidator(r"^[0-9]{4}\.[12]\Z", "Use o formato AAAA.1 ou AAAA.2.")],
    )
    objetivos = models.TextField()
    adaptacoes = models.TextField("adaptações")
    situacao = models.CharField("situação", max_length=12, choices=Situacao.choices, default=Situacao.RASCUNHO)
    versao = models.PositiveIntegerField("versão", default=1)
    autor = models.ForeignKey(User, on_delete=models.PROTECT)

    class Meta:
        ordering = ["estudante__nome", "-periodo", "-versao"]
        constraints = [models.UniqueConstraint(fields=["estudante", "periodo", "versao"], name="pei_versao_unica")]

    @property
    def editavel(self):
        return self.situacao in (self.Situacao.RASCUNHO, self.Situacao.DEVOLVIDO)


class HistoricoPEI(models.Model):
    pei = models.ForeignKey(PEI, on_delete=models.CASCADE, related_name="historico")
    situacao_anterior = models.CharField(max_length=12, choices=PEI.Situacao.choices)
    situacao_nova = models.CharField(max_length=12, choices=PEI.Situacao.choices)
    usuario = models.ForeignKey(User, on_delete=models.PROTECT)
    data_hora = models.DateTimeField(auto_now_add=True)
    justificativa = models.TextField(blank=True)

    class Meta:
        ordering = ["data_hora", "pk"]


class Acompanhamento(models.Model):
    estudante = models.ForeignKey(Estudante, on_delete=models.PROTECT, related_name="acompanhamentos")
    data = models.DateField(validators=[nao_futura])
    autor = models.ForeignKey(User, on_delete=models.PROTECT)
    orientacao_pedagogica = models.TextField("orientação pedagógica")
    observacao_sigilosa = models.TextField("observação sigilosa", blank=True)

    class Meta:
        ordering = ["-data", "-pk"]
