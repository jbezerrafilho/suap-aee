from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import EstudanteForm
from .models import Estudante
from .permissoes import EQUIPE, exige_grupo


@login_required
def home(request):
    return render(request, "aee/home.html", {"meus": request.user.estudantes.filter(ativo=True)})


@exige_grupo(EQUIPE)
def estudante_lista(request):
    q = request.GET.get("q", "").strip()
    necessidade = request.GET.get("necessidade", "")
    inativos = request.GET.get("inativos") == "1"
    qs = Estudante.objects.all() if inativos else Estudante.objects.filter(ativo=True)
    if q:
        qs = qs.filter(Q(nome__icontains=q) | Q(matricula__icontains=q))
    if necessidade:
        qs = qs.filter(necessidade=necessidade)
    return render(request, "aee/estudante_lista.html", {
        "page": Paginator(qs, 10).get_page(request.GET.get("page")),
        "q": q, "necessidade": necessidade, "inativos": inativos,
        "opcoes": Estudante.Necessidade.choices,
    })


@exige_grupo(EQUIPE)
def estudante_form(request, pk=None):
    objeto = get_object_or_404(Estudante, pk=pk) if pk else None
    form = EstudanteForm(request.POST or None, instance=objeto)
    if form.is_valid():
        form.save()
        messages.success(request, "Estudante salvo.")
        return redirect("estudante_lista")
    return render(request, "aee/form.html", {"form": form, "titulo": "Editar estudante" if pk else "Novo estudante"})


@require_POST
@exige_grupo(EQUIPE)
def estudante_inativar(request, pk):
    estudante = get_object_or_404(Estudante, pk=pk)
    estudante.ativo = False
    estudante.save(update_fields=["ativo"])
    messages.success(request, "Estudante inativado.")
    return redirect("estudante_lista")
