# SUAP-AEE

Django 5.2, Python 3.12+, SQLite.

## Windows (PowerShell)

    py -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python manage.py migrate
    .venv\Scripts\python manage.py popular_dados
    .venv\Scripts\python manage.py test
    .venv\Scripts\python manage.py runserver

Acesse http://127.0.0.1:8000/. Usuários: aee1, coord1, prof1, prof2 (senha `prova123`).

## Deploy (Render, Web Service)

- Build: `pip install -r requirements.txt && python manage.py migrate && python manage.py popular_dados`
- Start: `gunicorn config.wsgi`
- Variável de ambiente: `SECRET_KEY` (valor aleatório)

O SQLite no plano gratuito volta aos dados fictícios a cada reinício.
