import { lazy, Suspense } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import AppShell from './components/AppShell'
import ProtectedRoute from './components/ProtectedRoute'
import ComingSoonPage from './pages/ComingSoonPage'

const AssetPage = lazy(() => import('./pages/AssetPage'))
const DashboardPage = lazy(() => import('./pages/DashboardPage'))
const LoginPage = lazy(() => import('./pages/LoginPage'))
const MarketPage = lazy(() => import('./pages/MarketPage'))

export default function App() {
  return (
    <Routes>
      <Route
        path="/login"
        element={
          <Suspense fallback={<div className="app-loading">Carregando...</div>}>
            <LoginPage />
          </Suspense>
        }
      />
      <Route element={<ProtectedRoute />}>
        <Route element={<AppShell />}>
          <Route index element={<Navigate to="/dashboard" replace />} />
          <Route
            path="dashboard"
            element={
              <Suspense fallback={<div className="page-loading">Carregando dashboard...</div>}>
                <DashboardPage />
              </Suspense>
            }
          />
          <Route
            path="market"
            element={
              <Suspense fallback={<div className="page-loading">Carregando mercado...</div>}>
                <MarketPage />
              </Suspense>
            }
          />
          <Route
            path="market/:ticker"
            element={
              <Suspense fallback={<div className="page-loading">Carregando ativo...</div>}>
                <AssetPage />
              </Suspense>
            }
          />
          <Route path="portfolio" element={<ComingSoonPage />} />
          <Route path="orders" element={<ComingSoonPage />} />
          <Route path="watchlist" element={<ComingSoonPage />} />
          <Route path="ranking" element={<ComingSoonPage />} />
          <Route path="fixed-income" element={<ComingSoonPage />} />
          <Route path="settings" element={<ComingSoonPage />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  )
}
