from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

EQUIPE, COORD, DOCENTE = "equipe_aee", "coordenacao_aee", "docente"


def tem_grupo(user, *grupos):
    return user.groups.filter(name__in=grupos).exists()


def exige_grupo(*grupos):
    def decorador(view):
        @login_required
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if not tem_grupo(request.user, *grupos):
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return wrapper
    return decorador
