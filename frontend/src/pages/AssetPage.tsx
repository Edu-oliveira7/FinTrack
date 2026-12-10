import { ArrowDown, ArrowLeft, ArrowUp, Bell, CheckCircle2 } from 'lucide-react'
import { useEffect, useMemo, useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api/client'
import type { AssetDetail, Candle, Portfolio } from '../api/types'
import CandlestickChart from '../components/CandlestickChart'
import { useAuth } from '../auth/AuthContext'
import { apiError, currency, number, signedPercent } from '../utils/format'

const chartRanges = ['1D', '1S', '1M', '1A'] as const
type ChartRange = (typeof chartRanges)[number]

type CreatedOrder = {
  id: number
  status: string
  order_type: string
  side: string
  quantity: string
  execution_price: string | null
}

export default function AssetPage() {
  const { ticker = '' } = useParams()
  const { refreshAccount } = useAuth()
  const [asset, setAsset] = useState<AssetDetail | null>(null)
  const [candles, setCandles] = useState<Candle[]>([])
  const [portfolio, setPortfolio] = useState<Portfolio | null>(null)
  const [range, setRange] = useState<ChartRange>('1D')
  const [side, setSide] = useState<'BUY' | 'SELL'>('BUY')
  const [orderType, setOrderType] = useState<'MARKET' | 'LIMIT'>('LIMIT')
  const [quantity, setQuantity] = useState('100')
  const [limitPrice, setLimitPrice] = useState('')
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [orderMessage, setOrderMessage] = useState('')
  const [createdOrder, setCreatedOrder] = useState<CreatedOrder | null>(null)

  useEffect(() => {
    let active = true
    setLoading(true)
    Promise.all([
      api.get<AssetDetail>(`/assets/${encodeURIComponent(ticker)}/`),
      api.get<{ candles: Candle[] }>(`/assets/${encodeURIComponent(ticker)}/history/?range=${range}`),
      api.get<Portfolio>('/portfolio/'),
    ])
      .then(([assetResponse, historyResponse, portfolioResponse]) => {
        if (!active) return
        setAsset(assetResponse.data)
        setCandles(historyResponse.data.candles)
        setPortfolio(portfolioResponse.data)
        setLimitPrice((current) => current || Number(assetResponse.data.current_price).toFixed(2))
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
  }, [ticker, range])

  const position = useMemo(
    () => portfolio?.positions.find((item) => item.ticker === ticker) ?? null,
    [portfolio, ticker],
  )

  const estimate = useMemo(() => {
    const price = orderType === 'LIMIT' ? Number(limitPrice) : Number(asset?.current_price ?? 0)
    const gross = Number(quantity || 0) * price
    const fee = gross * 0.0003
    return { gross, fee, total: side === 'BUY' ? gross + fee : gross - fee }
  }, [asset?.current_price, limitPrice, orderType, quantity, side])

  async function submitOrder(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!asset) return
    setSubmitting(true)
    setError('')
    setOrderMessage('')
    setCreatedOrder(null)
    try {
      const response = await api.post<CreatedOrder>('/orders/', {
        asset: asset.ticker,
        side,
        quantity,
        order_type: orderType,
        ...(orderType === 'LIMIT' ? { limit_price: limitPrice } : {}),
      })
      setCreatedOrder(response.data)
      setOrderMessage(
        response.data.status === 'PENDING'
          ? 'Ordem limitada enviada e aguardando o preço-alvo.'
          : 'Ordem executada com sucesso.',
      )
      await refreshAccount()
      const [portfolioResponse, assetResponse] = await Promise.all([
        api.get<Portfolio>('/portfolio/'),
        api.get<AssetDetail>(`/assets/${encodeURIComponent(ticker)}/`),
      ])
      setPortfolio(portfolioResponse.data)
      setAsset(assetResponse.data)
    } catch (requestError) {
      setError(apiError(requestError))
    } finally {
      setSubmitting(false)
    }
  }

  if (loading && !asset) return <div className="page-loading">Carregando ativo...</div>
  if (!asset) return <div className="request-error" role="alert">{error || 'Ativo não encontrado.'}</div>

  const change = Number(asset.daily_change_pct)
  const trendClass = change >= 0 ? 'positive-text' : 'negative-text'
  return (
    <div className="asset-page">
      {error && <div className="inline-error" role="alert">{error}</div>}
      <div className="asset-summary">
        <div className="asset-title-group">
          <Link className="back-button" to="/market" aria-label="Voltar ao mercado"><ArrowLeft size={16} /></Link>
          <div className="asset-symbol-large">{asset.ticker.slice(0, 2)}</div>
          <div className="asset-name-block">
            <div className="asset-name-title">
              <h2>{asset.ticker}</h2>
              <span className="sector-chip">{asset.sector}</span>
            </div>
            <p>{asset.name}</p>
          </div>
        </div>
        <div className="asset-quote">
          <strong className="financial-number">{currency(asset.current_price)}</strong>
          <span className={`change-pill ${change >= 0 ? 'change-positive' : 'change-negative'}`}>
            {change >= 0 ? <ArrowUp size={11} /> : <ArrowDown size={11} />}
            {signedPercent(asset.daily_change_pct)} hoje
          </span>
        </div>
      </div>

      <div className="asset-workspace">
        <div className="asset-left-column">
          <section className="panel asset-chart-panel">
            <div className="asset-chart-toolbar">
              <div className="chart-ohlc">
                {candles.length > 0 && (
                  <>
                    <span>A <b>{currency(candles[candles.length - 1].open)}</b></span>
                    <span>Máx <b className="positive-text">{currency(candles[candles.length - 1].high)}</b></span>
                    <span>Mín <b className="negative-text">{currency(candles[candles.length - 1].low)}</b></span>
                    <span>F <b>{currency(candles[candles.length - 1].close)}</b></span>
                  </>
                )}
              </div>
              <div className="segmented-control" aria-label="Período do gráfico">
                {chartRanges.map((item) => (
                  <button
                    key={item}
                    className={range === item ? 'segment-active' : ''}
                    onClick={() => setRange(item)}
                  >
                    {item}
                  </button>
                ))}
              </div>
            </div>
            {candles.length ? (
              <CandlestickChart candles={candles} />
            ) : (
              <div className="chart-empty">Sem candles para este período.</div>
            )}
          </section>

          <section className="asset-stats-grid">
            <article className="panel asset-stat-card">
              <span>Abertura</span><strong>{currency(asset.opening_price)}</strong>
            </article>
            <article className="panel asset-stat-card">
              <span>Preço inicial</span><strong>{currency(asset.initial_price)}</strong>
            </article>
            <article className="panel asset-stat-card">
              <span>Variação do dia</span><strong className={trendClass}>{signedPercent(asset.daily_change_pct)}</strong>
            </article>
          </section>

          <section className="asset-lower-grid">
            <article className="panel position-card">
              <div className="panel-heading">
                <div><h3>Sua posição em {asset.ticker}</h3><p>Resumo da sua carteira simulada.</p></div>
                {position && <span className="position-status">Em carteira</span>}
              </div>
              {position ? (
                <div className="position-details-grid">
                  <div><span>Quantidade</span><strong>{number(position.quantity, 8)}</strong></div>
                  <div><span>Preço médio</span><strong>{currency(position.average_price)}</strong></div>
                  <div><span>Valor atual</span><strong>{currency(position.market_value)}</strong></div>
                  <div><span>Lucro não realizado</span><strong className={Number(position.unrealized_profit) >= 0 ? 'positive-text' : 'negative-text'}>{currency(position.unrealized_profit)}</strong></div>
                </div>
              ) : (
                <div className="empty-compact">Você ainda não possui este ativo.</div>
              )}
            </article>
            <article className="panel news-card">
              <div className="panel-heading"><div><h3>Notícias do mercado</h3><p>Eventos fictícios que podem afetar preços.</p></div></div>
              <div className="empty-compact">Nenhum evento de mercado ativo para este ativo.</div>
            </article>
          </section>
        </div>

        <aside className="panel trade-panel">
          <form onSubmit={submitOrder}>
            <div className="trade-side-tabs" role="tablist" aria-label="Lado da ordem">
              <button type="button" className={side === 'BUY' ? 'trade-buy-active' : ''} onClick={() => setSide('BUY')}>Comprar</button>
              <button type="button" className={side === 'SELL' ? 'trade-sell-active' : ''} onClick={() => setSide('SELL')}>Vender</button>
            </div>
            <label className="trade-field">
              Tipo de ordem
              <select value={orderType} onChange={(event) => setOrderType(event.target.value as 'MARKET' | 'LIMIT')}>
                <option value="LIMIT">Limitada</option>
                <option value="MARKET">A mercado</option>
              </select>
            </label>
            <label className="trade-field">
              Quantidade
              <input
                type="number"
                min="0.00000001"
                step="0.00000001"
                required
                value={quantity}
                onChange={(event) => setQuantity(event.target.value)}
              />
            </label>
            {orderType === 'LIMIT' && (
              <label className="trade-field">
                Preço limite (R$)
                <input
                  type="number"
                  min="0.01"
                  step="0.01"
                  required
                  value={limitPrice}
                  onChange={(event) => setLimitPrice(event.target.value)}
                />
              </label>
            )}
            <div className="trade-account-info">
              <div><span>Saldo disponível</span><strong>{currency(portfolio?.cash_balance ?? '0')}</strong></div>
              <div><span>Taxa simulada (0,03%)</span><strong>{currency(estimate.fee)}</strong></div>
              <div className="trade-total"><span>{side === 'BUY' ? 'Total estimado' : 'Total líquido estimado'}</span><strong>{currency(estimate.total)}</strong></div>
            </div>
            {error && <p className="trade-error" role="alert">{error}</p>}
            {orderMessage && (
              <p className="trade-success" role="status"><CheckCircle2 size={14} /> {orderMessage}</p>
            )}
            {createdOrder && (
              <p className="order-reference">Ordem #{createdOrder.id} · {createdOrder.order_type === 'LIMIT' ? 'limitada' : 'mercado'}</p>
            )}
            <button className={`button-primary trade-submit ${side === 'SELL' ? 'trade-submit-sell' : ''}`} disabled={submitting}>
              {submitting ? 'Enviando...' : `${side === 'BUY' ? 'Comprar' : 'Vender'} ${asset.ticker}`}
            </button>
            <p className="trade-disclaimer"><Bell size={12} /> Operações simuladas, sem dinheiro real.</p>
          </form>
        </aside>
      </div>
    </div>
  )
}
