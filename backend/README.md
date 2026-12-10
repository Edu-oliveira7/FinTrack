# FinTrack backend

Backend Django da plataforma simulada FinTrack.

## Requisitos

- Python 3.12+

## Desenvolvimento local

No PowerShell, a partir de `backend/`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py seed_market
python manage.py runserver
```

O SQLite é usado por padrão em `db.sqlite3`. Para PostgreSQL, configure `DATABASE_URL`
com uma URL PostgreSQL e instale as dependências de `requirements.txt`.

As configurações locais em `.env.example` são apenas para desenvolvimento. Em produção,
use `DJANGO_DEBUG=false`, uma `DJANGO_SECRET_KEY` forte e única (mínimo de 50 caracteres),
hosts permitidos e origens HTTPS exatas em `CORS_ALLOWED_ORIGINS` e
`CSRF_TRUSTED_ORIGINS`. O deploy exige HTTPS, HSTS e cookies Secure; o proxy deve
remover cabeçalhos encaminhados fornecidos pelo cliente e definir `X-Forwarded-Proto`.
O refresh JWT usa cookie HttpOnly com proteção CSRF; o access token fica apenas em
memória no frontend. Nunca inclua segredos em variáveis `VITE_*`.

O painel administrativo fica em `/admin/`; crie um usuário administrador com
`python manage.py createsuperuser`.

## Frontend

Em outro terminal, a partir da raiz do repositório:

```powershell
Set-Location frontend
npm install
npm run dev
```

O Vite fica em `http://localhost:5173`. Por padrão, a aplicação usa a API em
`http://localhost:8000/api`; para outro endereço, defina `VITE_API_BASE_URL` no
ambiente do frontend.

Para instalar a verificação de segredos antes de criar commits, na raiz do repositório:

```powershell
pre-commit install
```
