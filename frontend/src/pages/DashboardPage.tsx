import {
  ArrowDownRight,
  ArrowUpRight,
  BellRing,
  BriefcaseBusiness,
  CircleDollarSign,
  Clock3,
  History,
  Plus,
  X,
  Wallet,
} from 'lucide-react'
import { useEffect, useMemo, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'
import { api } from '../api/client'
import type {
  MarketOverview,
  PerformancePoint,
  Portfolio,
  PriceAlert,
  Transaction,
} from '../api/types'
import MarketAreaChart from '../components/MarketAreaChart'
import MetricCard from '../components/MetricCard'
import { apiError, currency, dateTime, number, signedPercent } from '../utils/format'

const allocationColors = ['#10e3a0', '#7c6cff', '#f7b955', '#49a7ff', '#ff5c7a', '#8a93a6']
const periods = ['1D', '1S', '1M', '1A'] as const

export default function DashboardPage() {
  const [portfolio, setPortfolio] = useState<Portfolio | null>(null)
  const [overview, setOverview] = useState<MarketOverview | null>(null)
  const [performance, setPerformance] = useState<PerformancePoint[]>([])
  const [transactions, setTransactions] = useState<Transaction[]>([])
  const [alerts, setAlerts] = useState<PriceAlert[]>([])
  const [period, setPeriod] = useState<(typeof periods)[number]>('1M')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [alertDialogOpen, setAlertDialogOpen] = useState(false)
  const [alertTicker, setAlertTicker] = useState('')
  const [alertCondition, setAlertCondition] = useState<'GTE' | 'LTE'>('GTE')
  const [alertTarget, setAlertTarget] = useState('')
  const [alertSaving, setAlertSaving] = useState(false)
  const [alertNotice, setAlertNotice] = useState('')

  useEffect(() => {
    let active = true
    setLoading(true)
    Promise.all([
      api.get<Portfolio>('/portfolio/'),
      api.get<MarketOverview>('/market/overview/'),
      api.get<PerformancePoint[]>(`/portfolio/performance/?range=${period}`),
      api.get<Transaction[]>('/transactions/'),
      api.get<PriceAlert[]>('/alerts/'),
    ])
      .then(([portfolioResponse, overviewResponse, performanceResponse, transactionsResponse, alertsResponse]) => {
        if (!active) return
        setPortfolio(portfolioResponse.data)
        setOverview(overviewResponse.data)
        setPerformance(performanceResponse.data)
        setTransactions(transactionsResponse.data)
        setAlerts(alertsResponse.data.filter((alert) => alert.triggered))
        setError('')
      })
      .catch((requestError: unknown) => {
        if (active) setError(apiError(requestError))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [period])

  const allocation = useMemo(() => {
    if (!portfolio) return []
    const sectors = new Map<string, number>()
    for (const position of portfolio.positions) {
      const sector =
        overview?.assets.find((asset) => asset.ticker === position.ticker)?.sector ??
        'Outros ativos'
      sectors.set(sector, (sectors.get(sector) ?? 0) + Number(position.market_value))
    }
    if (Number(portfolio.cash_balance) > 0) {
      sectors.set('Saldo em caixa', Number(portfolio.cash_balance))
    }
    return Array.from(sectors, ([name, value]) => ({ name, value }))
  }, [overview, portfolio])

  if (loading && !portfolio) {
    return <div className="page-loading">Carregando visão da carteira...</div>
  }
  if (error && !portfolio) {
    return <div className="request-error" role="alert">{error}</div>
  }
  if (!portfolio) return null

  const gainers = overview?.top_gainers ?? []
  const losers = overview?.top_losers ?? []

  async function createAlert(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setAlertSaving(true)
    setError('')
    try {
      await api.post('/alerts/', {
        asset: alertTicker,
        condition: alertCondition,
        target_price: alertTarget,
      })
      setAlertDialogOpen(false)
      setAlertTarget('')
      setAlertNotice(`Alerta de ${alertTicker} criado.`)
    } catch (requestError) {
      setError(apiError(requestError))
    } finally {
      setAlertSaving(false)
    }
  }

  return (
    <div className="dashboard-page">
      {error && <div className="inline-error" role="alert">{error}</div>}
      {alertNotice && (
        <div className="inline-success" role="status">
          <span>{alertNotice}</span>
          <button aria-label="Dispensar confirmação" onClick={() => setAlertNotice('')}>×</button>
        </div>
      )}
      <div className="section-intro">
        <div>
          <h2>Visão geral da carteira</h2>
          <p>Acompanhe sua evolução patrimonial e os destaques do pregão simulado.</p>
        </div>
        <div className="intro-actions">
          <button className="button-secondary" onClick={() => setAlertDialogOpen(true)}><BellRing size={14} /> Criar alerta</button>
          <Link className="button-primary" to="/market"><Plus size={15} /> Nova ordem</Link>
        </div>
      </div>

      {alertDialogOpen && (
        <div
          className="modal-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) setAlertDialogOpen(false)
          }}
        >
          <section className="panel alert-dialog" role="dialog" aria-modal="true" aria-labelledby="create-alert-title">
            <div className="dialog-heading">
              <div>
                <h2 id="create-alert-title">Criar alerta de preço</h2>
                <p>Você receberá uma notificação quando o ativo atingir o valor definido.</p>
              </div>
              <button className="icon-button" aria-label="Fechar" onClick={() => setAlertDialogOpen(false)}>
                <X size={17} />
              </button>
            </div>
            <form className="alert-form" onSubmit={createAlert}>
              <label>Ativo
                <select required value={alertTicker} onChange={(event) => setAlertTicker(event.target.value)}>
                  <option value="">Selecione um ativo</option>
                  {overview?.assets.map((asset) => (
                    <option value={asset.ticker} key={asset.ticker}>{asset.ticker} · {asset.name}</option>
                  ))}
                </select>
              </label>
              <label>Condição
                <select value={alertCondition} onChange={(event) => setAlertCondition(event.target.value as 'GTE' | 'LTE')}>
                  <option value="GTE">Maior ou igual a</option>
                  <option value="LTE">Menor ou igual a</option>
                </select>
              </label>
              <label>Preço-alvo (R$)
                <input type="number" min="0.01" step="0.01" required value={alertTarget} onChange={(event) => setAlertTarget(event.target.value)} />
              </label>
              <div className="dialog-actions">
                <button className="button-secondary" type="button" onClick={() => setAlertDialogOpen(false)}>Cancelar</button>
                <button className="button-primary" disabled={alertSaving}>{alertSaving ? 'Salvando...' : 'Criar alerta'}</button>
              </div>
            </form>
          </section>
        </div>
      )}

      <section className="metrics-grid" aria-label="Resumo da carteira">
        <MetricCard
          label="Patrimônio total"
          value={currency(portfolio.total_value)}
          hint="Saldo + posições"
          icon={<BriefcaseBusiness size={15} />}
          tone="positive"
        />
        <MetricCard
          label="Saldo disponível"
          value={currency(portfolio.cash_balance)}
          hint="Pronto para investir"
          icon={<Wallet size={15} />}
          tone="violet"
        />
        <MetricCard
          label="P&L não realizado"
          value={currency(portfolio.unrealized_profit)}
          hint="Posições em aberto"
          icon={Number(portfolio.unrealized_profit) >= 0 ? <ArrowUpRight size={15} /> : <ArrowDownRight size={15} />}
          tone={Number(portfolio.unrealized_profit) >= 0 ? 'positive' : 'negative'}
        />
        <MetricCard
          label="P&L realizado"
          value={currency(portfolio.realized_profit)}
          hint="Operações encerradas"
          icon={<CircleDollarSign size={15} />}
          tone={Number(portfolio.realized_profit) >= 0 ? 'positive' : 'negative'}
        />
      </section>

      <section className="dashboard-main-grid">
        <article className="panel performance-panel">
          <div className="panel-heading">
            <div>
              <h3>Evolução do patrimônio</h3>
              <p>Histórico baseado nos snapshots das suas operações.</p>
            </div>
            <div className="segmented-control" aria-label="Período do gráfico">
              {periods.map((option) => (
                <button
                  key={option}
                  className={period === option ? 'segment-active' : ''}
                  onClick={() => setPeriod(option)}
                >
                  {option}
                </button>
              ))}
            </div>
          </div>
          <div className="performance-chart">
            <MarketAreaChart data={performance} />
          </div>
        </article>

        <article className="panel allocation-panel">
          <div className="panel-heading">
            <div>
              <h3>Alocação da carteira</h3>
              <p>Distribuição por setor e saldo em caixa.</p>
            </div>
          </div>
          {allocation.length ? (
            <>
              <div className="allocation-chart">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={allocation}
                      dataKey="value"
                      nameKey="name"
                      innerRadius="62%"
                      outerRadius="88%"
                      paddingAngle={3}
                      stroke="none"
                    >
                      {allocation.map((entry, index) => (
                        <Cell key={entry.name} fill={allocationColors[index % allocationColors.length]} />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{ background: '#181d29', border: '1px solid #323a4b', borderRadius: 8, fontSize: 11 }}
                      formatter={(value) => [currency(Number(value)), 'Valor']}
                    />
                  </PieChart>
                </ResponsiveContainer>
                <div className="allocation-center">
                  <span>Ativos</span>
                  <strong>{portfolio.positions.length}</strong>
                </div>
              </div>
              <div className="allocation-legend">
                {allocation.map((entry, index) => (
                  <div className="legend-row" key={entry.name}>
                    <span className="legend-name"><i style={{ background: allocationColors[index % allocationColors.length] }} />{entry.name}</span>
                    <strong>{number((entry.value / Number(portfolio.total_value)) * 100, 1)}%</strong>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div className="empty-compact">Nenhuma alocação para exibir.</div>
          )}
        </article>
      </section>

      <section className="dashboard-bottom-grid">
        <article className="panel market-panorama">
          <div className="panel-heading">
            <div>
              <h3>Panorama do mercado</h3>
              <p>FTI10 · média dos ativos simulados</p>
            </div>
            <strong className="index-value">{number(overview?.fti10 ?? 0)} <small>pts</small></strong>
          </div>
          <div className="movers-columns">
            <div>
              <h4 className="positive-text">Maiores altas</h4>
              {gainers.slice(0, 3).map((asset) => (
                <Link className="mover-row" to={`/market/${asset.ticker}`} key={asset.ticker}>
                  <span><strong>{asset.ticker}</strong><small>{currency(asset.current_price)}</small></span>
                  <b className="positive-text">{signedPercent(asset.daily_change_pct)}</b>
                </Link>
              ))}
              {!gainers.length && <span className="empty-compact">Sem dados de ativos.</span>}
            </div>
            <div>
              <h4 className="negative-text">Maiores baixas</h4>
              {losers.slice(0, 3).map((asset) => (
                <Link className="mover-row" to={`/market/${asset.ticker}`} key={asset.ticker}>
                  <span><strong>{asset.ticker}</strong><small>{currency(asset.current_price)}</small></span>
                  <b className="negative-text">{signedPercent(asset.daily_change_pct)}</b>
                </Link>
              ))}
              {!losers.length && <span className="empty-compact">Sem dados de ativos.</span>}
            </div>
          </div>
        </article>

        <article className="panel activity-panel">
          <div className="panel-heading">
            <div>
              <h3>Últimas operações</h3>
              <p>Transações executadas na sua conta.</p>
            </div>
            <Link className="text-link" to="/portfolio">Ver carteira</Link>
          </div>
          {transactions.length ? (
            <div className="activity-list">
              {transactions.slice(0, 4).map((transaction) => (
                <div className="activity-row" key={transaction.id}>
                  <div className="activity-initial">{transaction.ticker.slice(0, 1)}</div>
                  <div className="activity-main">
                    <strong>{transaction.ticker}</strong>
                    <span>{transaction.side === 'BUY' ? 'Compra' : 'Venda'} · {number(transaction.quantity, 8)}</span>
                  </div>
                  <div className="activity-value">
                    <strong>{currency(Number(transaction.quantity) * Number(transaction.price))}</strong>
                    <span>{dateTime(transaction.executed_at)}</span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-compact"><History size={16} /> Suas operações aparecerão aqui.</div>
          )}
        </article>

        <article className="panel alerts-panel">
          <div className="panel-heading">
            <div>
              <h3>Alertas disparados</h3>
              <p>Notificações de preço da sua conta.</p>
            </div>
            <span className="alert-count">{alerts.length}</span>
          </div>
          {alerts.length ? (
            <div className="alert-list">
              {alerts.slice(0, 3).map((alert) => (
                <Link className="alert-row" to={`/market/${alert.ticker}`} key={alert.id}>
                  <span className="alert-symbol">↗</span>
                  <span className="alert-copy">
                    <strong>{alert.ticker} · {currency(alert.target_price)}</strong>
                    <small>{alert.condition === 'GTE' ? 'Atingiu ou superou o preço-alvo' : 'Atingiu ou ficou abaixo do preço-alvo'}</small>
                  </span>
                  <Clock3 size={13} />
                </Link>
              ))}
            </div>
          ) : (
            <div className="empty-compact"><BellRing size={15} /> Nenhum alerta disparado.</div>
          )}
        </article>
      </section>
    </div>
  )
}
