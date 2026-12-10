import {
  Activity,
  Bell,
  ChartNoAxesCombined,
  ChevronDown,
  CircleDollarSign,
  LayoutDashboard,
  LogOut,
  Menu,
  Search,
  Settings,
  Star,
  TrendingUp,
  Wallet,
  X,
} from 'lucide-react'
import { useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import type { LucideIcon } from 'lucide-react'
import { useAuth } from '../auth/AuthContext'

const navigation: { label: string; path: string; icon: LucideIcon }[] = [
  { label: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
  { label: 'Mercado', path: '/market', icon: ChartNoAxesCombined },
  { label: 'Carteira', path: '/portfolio', icon: Wallet },
  { label: 'Ordens', path: '/orders', icon: Activity },
  { label: 'Watchlist', path: '/watchlist', icon: Star },
  { label: 'Ranking', path: '/ranking', icon: TrendingUp },
  { label: 'Renda fixa', path: '/fixed-income', icon: CircleDollarSign },
  { label: 'Configurações', path: '/settings', icon: Settings },
]

const titles: Record<string, string> = {
  '/dashboard': 'Dashboard',
  '/market': 'Mercado',
  '/portfolio': 'Carteira',
  '/orders': 'Ordens',
  '/watchlist': 'Watchlist',
  '/ranking': 'Ranking',
  '/fixed-income': 'Renda fixa',
  '/settings': 'Configurações',
}

export default function AppShell() {
  const { account, logout } = useAuth()
  const [menuOpen, setMenuOpen] = useState(false)
  const [search, setSearch] = useState('')
  const navigate = useNavigate()
  const location = useLocation()
  const pageTitle =
    location.pathname.startsWith('/market/') && location.pathname !== '/market'
      ? 'Ativo'
      : titles[location.pathname] ?? 'FinTrack'

  function signOut() {
    void logout().then(
      () => navigate('/login', { replace: true }),
      () => navigate('/login', { replace: true }),
    )
  }

  return (
    <div className="app-shell">
      {menuOpen && (
        <button
          aria-label="Fechar menu"
          className="sidebar-backdrop"
          onClick={() => setMenuOpen(false)}
        />
      )}
      <aside className={`sidebar ${menuOpen ? 'sidebar-open' : ''}`}>
        <div className="brand-row">
          <div className="brand-mark">F</div>
          <span className="brand-name">FinTrack</span>
          <span className="brand-live" title="Simulação ativa" />
          <button
            className="icon-button sidebar-close"
            aria-label="Fechar menu"
            onClick={() => setMenuOpen(false)}
          >
            <X size={17} />
          </button>
        </div>
        <nav className="side-nav" aria-label="Navegação principal">
          {navigation.map(({ label, path, icon: Icon }) => (
            <NavLink
              key={path}
              to={path}
              onClick={() => setMenuOpen(false)}
              className={({ isActive }) => `nav-link ${isActive ? 'nav-link-active' : ''}`}
            >
              <Icon size={16} strokeWidth={1.8} />
              <span>{label}</span>
              {path === '/orders' && <span className="nav-count">0</span>}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="account-mini">
            <div className="avatar">{account?.username.slice(0, 2).toUpperCase()}</div>
            <div className="account-copy">
              <strong>{account?.username}</strong>
              <span>Conta simulada</span>
            </div>
            <button className="icon-button" aria-label="Sair" onClick={signOut}>
              <LogOut size={15} />
            </button>
          </div>
        </div>
      </aside>

      <div className="main-column">
        <header className="topbar">
          <button
            className="icon-button mobile-menu"
            aria-label="Abrir menu"
            onClick={() => setMenuOpen(true)}
          >
            <Menu size={19} />
          </button>
          <div className="global-search">
            <Search size={15} />
            <input
              aria-label="Buscar ativo"
              placeholder="Buscar ticker ou ativo (ex.: PETR4, VALE3, BTC)"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === 'Enter' && search.trim()) {
                  navigate(`/market?search=${encodeURIComponent(search.trim())}`)
                }
              }}
            />
            <kbd>⌘ K</kbd>
          </div>
          <span className="simulator-badge">
            <span className="simulator-icon">ϟ</span>
            SIMULADOR · dinheiro fictício
          </span>
          <div className="market-status">
            <span className="status-dot" />
            Pregão simulado
          </div>
          <div className="topbar-balance">
            <span>Saldo disponível</span>
            <strong>{formatCurrency(account?.balance ?? '0')}</strong>
          </div>
          <button className="icon-button notification-button" aria-label="Notificações">
            <Bell size={17} />
            <span className="notification-dot" />
          </button>
          <button className="user-menu" aria-label="Menu da conta">
            <span className="avatar avatar-small">
              {account?.username.slice(0, 2).toUpperCase()}
            </span>
            <ChevronDown size={14} />
          </button>
        </header>
        <main className="main-content">
          <div className="page-heading">
            <div>
              <p className="eyebrow">FINTRACK / {pageTitle.toUpperCase()}</p>
              <h1>{pageTitle}</h1>
            </div>
            <span className="simulator-badge page-simulator-badge">
              <span className="simulator-icon">ϟ</span>
              SIMULADOR · dinheiro fictício
            </span>
          </div>
          <Outlet />
        </main>
      </div>
    </div>
  )
}

function formatCurrency(value: string) {
  return Number(value).toLocaleString('pt-BR', {
    style: 'currency',
    currency: 'BRL',
  })
}
