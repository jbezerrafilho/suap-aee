from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Max, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import AcompanhamentoForm, EstudanteForm, PEIForm
from .models import PEI, Acompanhamento, Estudante, HistoricoPEI
from .permissoes import COORD, DOCENTE, EQUIPE, exige_grupo, tem_grupo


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


S = PEI.Situacao
# destino: (situações de origem, grupo autorizado)
TRANSICOES = {
    S.EM_ANALISE: ((S.RASCUNHO, S.DEVOLVIDO), EQUIPE),
    S.APROVADO: ((S.EM_ANALISE,), COORD),
    S.DEVOLVIDO: ((S.EM_ANALISE,), COORD),
}


def pagina_pei(request, pei, erro="", status=200):
    return render(request, "aee/pei_detalhe.html", {
        "pei": pei, "erro": erro,
        "equipe": tem_grupo(request.user, EQUIPE),
        "coord": tem_grupo(request.user, COORD),
    }, status=status)


@exige_grupo(EQUIPE, COORD)
def pei_lista(request):
    return render(request, "aee/pei_lista.html", {"peis": PEI.objects.select_related("estudante")})


@exige_grupo(EQUIPE, COORD)
def pei_detalhe(request, pk):
    return pagina_pei(request, get_object_or_404(PEI, pk=pk))


@exige_grupo(EQUIPE)
def pei_novo(request, estudante_pk):
    estudante = get_object_or_404(Estudante, pk=estudante_pk)
    form = PEIForm(request.POST or None, instance=PEI(estudante=estudante, autor=request.user))
    if form.is_valid():
        return redirect("pei_detalhe", form.save().pk)
    return render(request, "aee/form.html", {"form": form, "titulo": f"Novo PEI de {estudante}"})


@exige_grupo(EQUIPE)
@transaction.atomic
def pei_editar(request, pk):
    pei = get_object_or_404(PEI.objects.select_for_update(), pk=pk)
    if not pei.editavel:
        raise PermissionDenied
    form = PEIForm(request.POST or None, instance=pei)
    if form.is_valid():
        form.save()
        return redirect("pei_detalhe", pk)
    return render(request, "aee/form.html", {"form": form, "titulo": "Editar PEI"})


@require_POST
@exige_grupo(EQUIPE, COORD)
@transaction.atomic
def pei_transicao(request, pk):
    pei = get_object_or_404(PEI.objects.select_for_update(), pk=pk)
    destino = request.POST.get("situacao")
    if destino not in TRANSICOES:
        return pagina_pei(request, pei, "Transição inválida.", 400)
    origens, grupo = TRANSICOES[destino]
    if not tem_grupo(request.user, grupo):
        raise PermissionDenied
    if pei.situacao not in origens:
        return pagina_pei(request, pei, "Transição inválida para a situação atual.", 400)
    justificativa = request.POST.get("justificativa", "").strip()
    if destino == S.DEVOLVIDO and not justificativa:
        return pagina_pei(request, pei, "A devolução exige justificativa.", 400)
    HistoricoPEI.objects.create(
        pei=pei, situacao_anterior=pei.situacao, situacao_nova=destino,
        usuario=request.user, justificativa=justificativa,
    )
    pei.situacao = destino
    pei.save(update_fields=["situacao"])
    messages.success(request, "Situação atualizada.")
    return redirect("pei_detalhe", pk)


@require_POST
@exige_grupo(EQUIPE)
@transaction.atomic
def pei_nova_versao(request, pk):
    pei = get_object_or_404(PEI.objects.select_for_update(), pk=pk)
    posterior = PEI.objects.filter(estudante=pei.estudante, periodo=pei.periodo, versao__gt=pei.versao)
    if pei.situacao != S.APROVADO or posterior.exists():
        return pagina_pei(request, pei, "Só a última versão aprovada gera uma nova versão.", 400)
    novo = PEI.objects.create(
        estudante=pei.estudante, periodo=pei.periodo, objetivos=pei.objetivos,
        adaptacoes=pei.adaptacoes, versao=pei.versao + 1, autor=request.user,
    )
    return redirect("pei_detalhe", novo.pk)


@login_required
def estudante_detalhe(request, pk):
    equipe = tem_grupo(request.user, EQUIPE)
    # Docente só alcança estudantes aos quais está vinculado (404 nos demais).
    if equipe:
        estudante = get_object_or_404(Estudante, pk=pk)
    elif tem_grupo(request.user, DOCENTE):
        estudante = get_object_or_404(request.user.estudantes, pk=pk)
    else:
        raise PermissionDenied
    # A observação sigilosa nem é consultada para quem não é da equipe.
    campos = ["data", "orientacao_pedagogica", "autor__username"]
    if equipe:
        campos.append("observacao_sigilosa")
    return render(request, "aee/estudante_detalhe.html", {
        "estudante": estudante, "equipe": equipe,
        "acompanhamentos": estudante.acompanhamentos.order_by("-data", "-pk").values(*campos),
    })


@exige_grupo(EQUIPE)
def acompanhamento_novo(request, estudante_pk):
    estudante = get_object_or_404(Estudante, pk=estudante_pk)
    instancia = Acompanhamento(estudante=estudante, autor=request.user)
    form = AcompanhamentoForm(request.POST or None, instance=instancia)
    if form.is_valid():
        form.save()
        messages.success(request, "Acompanhamento registrado.")
        return redirect("estudante_detalhe", estudante.pk)
    return render(request, "aee/form.html", {"form": form, "titulo": f"Novo acompanhamento de {estudante}"})


@exige_grupo(EQUIPE, COORD)
def painel(request):
    # Uma única consulta agregada (sem N+1); quem está há mais tempo sem registro vem primeiro.
    estudantes = (
        Estudante.objects.filter(ativo=True)
        .annotate(total=Count("acompanhamentos"), ultimo=Max("acompanhamentos__data"))
        .filter(total__gt=0)
        .order_by("ultimo", "nome")
    )
    return render(request, "aee/painel.html", {"estudantes": estudantes, "equipe": tem_grupo(request.user, EQUIPE)})
