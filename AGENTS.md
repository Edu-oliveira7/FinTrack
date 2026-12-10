# FinTrack — instruções para o agente

Plataforma de investimentos SIMULADA (paper trading) para portfólio. Dinheiro e dados
são fictícios, gerados por um motor de mercado no backend. NÃO usar APIs externas de cotação.

## Stack
- Backend (`backend/`): Python, Django, Django REST Framework, SimpleJWT, django-cors-headers.
  SQLite no dev, PostgreSQL no deploy via variáveis de ambiente. Sem Docker.
- Frontend (`frontend/`): React + Vite, Tailwind CSS, React Router, Axios,
  Lightweight Charts (candles), Recharts (área/donut).

## Idioma
- UI em português do Brasil, moeda R$ 1.234,56.
- Código, commits e comentários em inglês.

## Regras de código
- Dinheiro SEMPRE com `Decimal`/`DecimalField`, nunca float.
- Lógica de negócio em `services.py` de cada app; views finas, serializers só validam/serializam.
- Execução de ordens com `transaction.atomic()` + `select_for_update()` na Account.
- Transaction é imutável (nunca editar/apagar).
- Commits pequenos no padrão Conventional Commits (feat:, fix:, test:, docs:, chore:).
- Nunca commitar `.env`, `db.sqlite3`, `.venv`, `node_modules`.
- Toda regra de negócio nova precisa de teste.

## Documentação
- Regras de negócio completas: `docs/business-rules.md` (fonte da verdade; leia antes de
  mexer em market, trading ou portfolio).
- Design: prints em `docs/design/` (seguir fielmente no frontend). Tema escuro #0B0E14,
  verde #10E3A0 (ganho), coral #FF5C7A (perda), violeta #7C6CFF, fontes Inter e JetBrains Mono.

## Como trabalhar
- Faça UMA fase por vez, rode os testes, resuma o que mudou e pare.
- Se algo estiver ambíguo, escolha a opção mais simples, registre em `docs/decisions.md`
  e siga em frente; só pergunte se for bloqueante.
- Comandos: backend `python manage.py test` | frontend `npm run dev` / `npm run build`.