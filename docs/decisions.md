# Decisões de implementação

## Fase 2: mercado

- `volatility` e `trend` são tratados como parâmetros anualizados no GBM; o ano usa
  365,25 dias.
- As faixas de candles são: `1D` (5 minutos), `1S` (1 hora), `1M` (1 dia) e `1A`
  (1 semana). Os intervalos usam o fuso horário configurado pelo Django.
- Como ainda não há pesos de índice no modelo de ativos, o FTI10 é a média igualmente
  ponderada dos preços dos ativos ativos.
- O caminho browniano usa incrementos horários de `random.Random(seed)`, acumulados
  desde 2020-01-01 UTC. Assim, cotações e candles são reproduzíveis e temporalmente
  coerentes, sem worker ou agendador, e não dependem da criação do registro.
