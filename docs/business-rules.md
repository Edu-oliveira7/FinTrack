# Regras de negócio do FinTrack

## 1. Conta
- Todo usuário nasce com Account e saldo inicial fictício de R$ 100.000,00 (settings).
- Saldo nunca fica negativo.
- Patrimônio = saldo disponível + soma(quantidade × preço atual das posições).
- Ação "resetar conta": volta ao saldo inicial e apaga posições e ordens.

## 2. Ativos
- Campos: ticker, nome, setor, preço inicial, volatilidade (σ), tendência (μ), seed.
- `python manage.py seed_market` cria ~10 ativos fictícios (PETR4, VALE3, ITUB4, WEGE3,
  MGLU3, BBAS3, BTC, ETH...).

## 3. Motor de preços (market/engine.py)
- Movimento browniano geométrico:
  novo_preco = preco × exp((μ − σ²/2)·Δt + σ·√Δt·Z)
- DETERMINÍSTICO: preço em um instante = f(seed do ativo, timestamp) via random.Random.
  Sem worker nem agendador; histórico reproduzível.
- Preço mínimo R$ 0,01.
- Candles OHLC para 1D, 1S, 1M, 1A.
- MarketEvent: notícia fictícia que altera a tendência de um ativo/setor por um período.

## 4. Pregão
- Horário configurável (padrão 10h–17h, seg–sex).
- Fora do horário: ordem a mercado é recusada; ordem limitada fica pendente.

## 5. Índice e variações
- FTI10 = média ponderada dos preços dos ativos.
- Variação do dia = (preço atual − abertura) / abertura × 100.
- Maiores altas/baixas = ranking por variação do dia.

## 6. Ordens
Tipos: MARKET, LIMIT. Lados: BUY, SELL. Status: PENDING, EXECUTED, CANCELLED, REJECTED.
- Taxa de corretagem: 0,03% por operação (configurável).
- Compra a mercado: valida pregão, quantidade > 0 e saldo ≥ quantidade × preço + taxa.
  Debita saldo, cria/atualiza posição, grava Transaction.
- Venda a mercado: valida posição ≥ quantidade (sem venda a descoberto).
  Credita quantidade × preço − taxa, reduz posição (remove se zerar), grava Transaction.
- Limitada: fica PENDING e RESERVA saldo (compra) ou ativos (venda). Executa quando
  preço ≤ alvo (compra) ou ≥ alvo (venda), verificada a cada leitura de preço.
  Cancelar libera a reserva.

## 7. Carteira
- Position guarda quantidade e preço médio (pm).
- Compra: novo_pm = (qtd_atual × pm_atual + qtd_nova × preço) / (qtd_atual + qtd_nova)
- Venda: pm NÃO muda.
- Lucro não realizado = (preço atual − pm) × quantidade.
- Lucro realizado = (preço de venda − pm) × quantidade vendida (gravado na Transaction).
- Rentabilidade % = lucro / valor investido × 100.
- Alocação % = valor da posição / patrimônio total × 100.

## 8. Histórico e snapshots
- Transaction imutável: tipo, ativo, quantidade, preço, taxa, lucro realizado, data.
- PortfolioSnapshot grava o patrimônio periodicamente e a cada operação (gráfico de evolução).

## 9. Watchlist e alertas
- Watchlist de ativos favoritos.
- Alerta de preço (ativo, condição >= ou <=, valor): dispara uma vez e gera Notification.

## 10. Ranking
- Ordena usuários por rentabilidade % sobre o saldo inicial (semanal, mensal, geral),
  calculada a partir dos snapshots.

## 11. Renda fixa
- Produtos com taxa (% do CDI fictício), prazo e valor mínimo.
- Rendimento = valor × (1 + taxa_diária)^dias_úteis.
- Resgate antecipado com penalidade.

## 12. Exemplo numérico
Saldo R$ 10.000. Compra 100 PETR4 a R$ 30 → saldo R$ 7.000 (sem taxa no exemplo), pm 30.
Compra 50 a R$ 36 → pm = (100×30 + 50×36)/150 = R$ 32.
Preço vai a R$ 40 → lucro não realizado = (40 − 32) × 150 = R$ 1.200 (+25%).
Vende 50 a R$ 40 → credita R$ 2.000, lucro realizado R$ 400, resta 100 @ R$ 32.

## API (prefixo /api/)
POST auth/register, auth/login, auth/refresh | GET auth/me | POST account/reset
GET market/overview | GET assets/ | GET assets/{ticker}/ | GET assets/{ticker}/history?range=
POST orders/ | GET orders/?status= | POST orders/{id}/cancel/
GET portfolio/ | GET portfolio/performance?range= | GET transactions/
CRUD watchlist/ e alerts/ | GET notifications/ | GET ranking/?period=