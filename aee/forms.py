from django import forms
from django.contrib.auth.models import User

from .models import PEI, Acompanhamento, Estudante
from .permissoes import DOCENTE


class DataInput(forms.DateInput):
    input_type = "date"

    def __init__(self):
        super().__init__(format="%Y-%m-%d")


class EstudanteForm(forms.ModelForm):
    class Meta:
        model = Estudante
        fields = ["matricula", "nome", "data_nascimento", "curso", "necessidade", "docentes"]
        widgets = {"data_nascimento": DataInput()}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["docentes"].queryset = User.objects.filter(groups__name=DOCENTE).order_by("username")


class PEIForm(forms.ModelForm):
    class Meta:
        model = PEI
        fields = ["periodo", "objetivos", "adaptacoes"]

    def clean_periodo(self):
        periodo = self.cleaned_data["periodo"]
        outros = PEI.objects.filter(estudante=self.instance.estudante, periodo=periodo)
        if not self.instance.pk:
            if outros.exists():
                raise forms.ValidationError("Já existe um PEI deste estudante neste período.")
        elif periodo != self.initial["periodo"]:
            raise forms.ValidationError("O período não pode ser alterado.")
        return periodo


class AcompanhamentoForm(forms.ModelForm):
    class Meta:
        model = Acompanhamento
        fields = ["data", "orientacao_pedagogica", "observacao_sigilosa"]
        widgets = {"data": DataInput()}
