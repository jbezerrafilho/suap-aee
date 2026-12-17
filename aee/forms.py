from django import forms
from django.contrib.auth.models import User

from .models import Estudante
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
