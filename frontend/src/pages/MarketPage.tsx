import { ArrowDown, ArrowUp, Search, Star } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { api } from '../api/client'
import type { MarketOverview } from '../api/types'
import { apiError, currency, number, signedPercent } from '../utils/format'

type WatchlistEntry = { id: number; asset: string; ticker: string }

const sectorFilters = ['Todos', 'Energia', 'Mineração', 'Financeiro', 'Indústria', 'Varejo', 'Criptoativos', 'ETF', 'Imobiliário']

export default function MarketPage() {
  const [overview, setOverview] = useState<MarketOverview | null>(null)
  const [watchlist, setWatchlist] = useState<WatchlistEntry[]>([])
  const [sector, setSector] = useState('Todos')
  const [search, setSearch] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const location = useLocation()

  useEffect(() => {
    const params = new URLSearchParams(location.search)
    setSearch(params.get('search') ?? '')
  }, [location.search])

  async function load() {
    setLoading(true)
    try {
      const [marketResponse, watchlistResponse] = await Promise.all([
        api.get<MarketOverview>('/market/overview/'),
        api.get<WatchlistEntry[]>('/watchlist/'),
      ])
      setOverview(marketResponse.data)
      setWatchlist(watchlistResponse.data)
      setError('')
    } catch (requestError) {
      setError(apiError(requestError))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void load()
  }, [])

  const assets = useMemo(() => {
    const query = search.trim().toLocaleLowerCase('pt-BR')
    return (overview?.assets ?? []).filter((asset) => {
      const matchesSector = sector === 'Todos' || asset.sector === sector
      const matchesSearch =
        !query ||
        asset.ticker.toLocaleLowerCase('pt-BR').includes(query) ||
        asset.name.toLocaleLowerCase('pt-BR').includes(query)
      return matchesSector && matchesSearch
    })
  }, [overview, search, sector])

  async function toggleWatchlist(ticker: string) {
    const existing = watchlist.find((item) => item.ticker === ticker)
    try {
      if (existing) {
        await api.delete(`/watchlist/${existing.id}/`)
        setWatchlist((current) => current.filter((entry) => entry.id !== existing.id))
      } else {
        const response = await api.post<WatchlistEntry>('/watchlist/', { asset: ticker })
        setWatchlist((current) => [...current, response.data])
      }
    } catch (requestError) {
      setError(apiError(requestError))
    }
  }

  if (loading && !overview) return <div className="page-loading">Carregando ativos...</div>
  if (!overview) return <div className="request-error" role="alert">{error}</div>

  const gainers = overview.assets.filter((asset) => Number(asset.daily_change_pct) >= 0).length
  const losers = overview.assets.length - gainers
  return (
    <div className="market-page">
      {error && <div className="inline-error" role="alert">{error}</div>}
      <section className="market-stats">
        <div className="market-stat">
          <span>Índice FTI10</span>
          <strong className="financial-number">{number(overview.fti10, 0)} <small>pts</small></strong>
        </div>
        <div className="market-stat">
          <span>Ativos simulados</span>
          <strong className="financial-number">{overview.assets.length}</strong>
        </div>
        <div className="market-stat">
          <span>Variação positiva / negativa</span>
          <strong><b className="positive-text">{gainers} em alta</b><i> / </i><b className="negative-text">{losers} em baixa</b></strong>
        </div>
        <div className="market-stat market-asof">
          <span>Cotações reproduzíveis</span>
          <strong>{new Date(overview.as_of).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })}</strong>
        </div>
      </section>

      <div className="market-toolbar">
        <div className="sector-tabs" role="tablist" aria-label="Filtrar por setor">
          {sectorFilters.map((filter) => (
            <button
              key={filter}
              role="tab"
              aria-selected={sector === filter}
              className={sector === filter ? 'sector-active' : ''}
              onClick={() => setSector(filter)}
            >
              {filter}
            </button>
          ))}
        </div>
        <label className="market-filter">
          <Search size={14} />
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Filtrar ativos..."
          />
        </label>
      </div>

      <section className="panel market-table-panel">
        <div className="table-scroll">
          <table className="market-table">
            <thead>
              <tr>
                <th>Ativo</th>
                <th>Setor</th>
                <th className="align-right">Preço</th>
                <th className="align-right">Var. dia</th>
                <th className="align-right">Ações</th>
              </tr>
            </thead>
            <tbody>
              {assets.map((asset) => {
                const change = Number(asset.daily_change_pct)
                const favorite = watchlist.some((item) => item.ticker === asset.ticker)
                return (
                  <tr key={asset.ticker}>
                    <td>
                      <Link className="asset-identity" to={`/market/${asset.ticker}`}>
                        <span className={`ticker-avatar ticker-${asset.ticker.toLowerCase().replace(/[^a-z0-9]/g, '')}`}>{asset.ticker.slice(0, 2)}</span>
                        <span><strong>{asset.ticker}</strong><small>{asset.name}</small></span>
                      </Link>
                    </td>
                    <td><span className="sector-label">{asset.sector}</span></td>
                    <td className="align-right financial-number price-cell">{currency(asset.current_price)}</td>
                    <td className="align-right">
                      <span className={`change-pill ${change >= 0 ? 'change-positive' : 'change-negative'}`}>
                        {change >= 0 ? <ArrowUp size={11} /> : <ArrowDown size={11} />}
                        {signedPercent(asset.daily_change_pct)}
                      </span>
                    </td>
                    <td className="align-right">
                      <div className="table-actions">
                        <button
                          className={`icon-button watch-button ${favorite ? 'watch-active' : ''}`}
                          aria-label={`${favorite ? 'Remover' : 'Adicionar'} ${asset.ticker} ${favorite ? 'da' : 'à'} watchlist`}
                          onClick={() => void toggleWatchlist(asset.ticker)}
                        >
                          <Star size={15} fill={favorite ? 'currentColor' : 'none'} />
                        </button>
                        <Link className="button-trade" to={`/market/${asset.ticker}`}>Negociar</Link>
                      </div>
                    </td>
                  </tr>
                )
              })}
              {!assets.length && (
                <tr><td className="table-empty" colSpan={5}>Nenhum ativo corresponde aos filtros.</td></tr>
              )}
            </tbody>
          </table>
        </div>
        <footer className="table-footer">
          <span>{assets.length} ativos listados</span>
          <span>Valores em reais · ambiente simulado</span>
        </footer>
      </section>
    </div>
  )
}
