import axios from 'axios'
import { ArrowRight, BarChart3, ShieldCheck } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'

type FieldName = 'username' | 'email' | 'password'
type FieldErrors = Partial<Record<FieldName, string>>

function getApiError(value: unknown) {
  const messages = Array.isArray(value)
    ? value.filter((item): item is string => typeof item === 'string')
    : typeof value === 'string'
      ? [value]
      : []
  if (messages.length === 0) return ''
  if (messages.some((message) => /entirely numeric|numeric password|numéric|apenas números|somente números/i.test(message))) {
    return 'A senha não pode conter apenas números.'
  }
  if (messages.some((message) => /already exists|já existe|já está em uso/i.test(message))) {
    return 'Esse usuário já está em uso.'
  }
  if (messages.some((message) => /too common|muito comum/i.test(message))) {
    return 'Escolha uma senha menos comum.'
  }
  if (messages.some((message) => /too similar|muito similar|muito parecida|muito semelhante/i.test(message))) {
    return 'Escolha uma senha menos parecida com seus dados.'
  }
  if (messages.some((message) => /at least 8|pelo menos 8/i.test(message))) {
    return 'A senha precisa ter pelo menos 8 caracteres.'
  }
  return messages[0]
}

export default function LoginPage() {
  const { login, register } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [isRegister, setIsRegister] = useState(false)
  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({})
  const [submitting, setSubmitting] = useState(false)
  const passwordLength = Array.from(password).length

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setFieldErrors({})

    const validationErrors: FieldErrors = {}
    if (!username.trim()) validationErrors.username = 'Informe um usuário.'
    if (isRegister && !email.trim()) {
      validationErrors.email = 'Informe seu e-mail.'
    } else if (isRegister && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      validationErrors.email = 'Digite um e-mail válido.'
    }
    if (passwordLength < 8) {
      validationErrors.password = `Faltam ${8 - passwordLength} caracteres para o mínimo de 8.` // pragma: allowlist secret
    }
    if (Object.keys(validationErrors).length > 0) {
      setFieldErrors(validationErrors)
      return
    }

    setSubmitting(true)
    try {
      if (isRegister) await register(username.trim(), email.trim(), password)
      else await login(username.trim(), password)
      const from = (location.state as { from?: { pathname?: string } } | null)?.from
        ?.pathname
      navigate(from ?? '/dashboard', { replace: true })
    } catch (requestError) {
      const data = axios.isAxiosError(requestError)
        ? requestError.response?.data as Record<string, unknown> | undefined
        : undefined
      if (!data) {
        setError('Não foi possível conectar à API. Verifique se o servidor Django está ativo.')
      } else {
        const apiFieldErrors: FieldErrors = {}
        for (const field of ['username', 'email', 'password'] as const) {
          const message = getApiError(data[field])
          if (message) apiFieldErrors[field] = message
        }
        setFieldErrors(apiFieldErrors)
        const detail = getApiError(data.detail ?? data.non_field_errors)
        if (detail) setError(detail)
        else if (Object.keys(apiFieldErrors).length === 0) {
          setError('Confira os dados informados e tente novamente.')
        }
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-panel">
        <div className="auth-brand">
          <div className="brand-mark">F</div>
          <span className="brand-name">FinTrack</span>
        </div>
        <div className="auth-copy">
          <span className="simulator-badge">
            <span className="simulator-icon">ϟ</span>
            SIMULADOR · dinheiro fictício
          </span>
          <h1>{isRegister ? 'Crie sua conta' : 'Invista com confiança.'}</h1>
          <p>
            {isRegister
              ? 'Comece a explorar o mercado sem riscos, usando dinheiro fictício.'
              : 'Pratique estratégias, acompanhe o mercado e evolua no seu ritmo.'}
          </p>
        </div>
        <form className="auth-form" noValidate onSubmit={submit}>
          <label>
            Usuário
            <input
              id="auth-username"
              autoComplete="username"
              aria-invalid={Boolean(fieldErrors.username)}
              aria-describedby={fieldErrors.username ? 'username-error' : undefined}
              value={username}
              onChange={(event) => {
                setUsername(event.target.value)
                setFieldErrors((current) => ({ ...current, username: undefined }))
                setError('')
              }}
              placeholder="Seu nome de usuário"
            />
            {fieldErrors.username && <small id="username-error" className="auth-field-error">{fieldErrors.username}</small>}
          </label>
          {isRegister && (
            <label>
              E-mail
              <input
                id="auth-email"
                type="email"
                autoComplete="email"
                aria-invalid={Boolean(fieldErrors.email)}
                aria-describedby={fieldErrors.email ? 'email-error' : undefined}
                value={email}
                onChange={(event) => {
                  setEmail(event.target.value)
                  setFieldErrors((current) => ({ ...current, email: undefined }))
                  setError('')
                }}
                placeholder="voce@email.com"
              />
              {fieldErrors.email && <small id="email-error" className="auth-field-error">{fieldErrors.email}</small>}
            </label>
          )}
          <label>
            Senha
            <input
              id="auth-password"
              type="password"
              autoComplete={isRegister ? 'new-password' : 'current-password'}
              aria-invalid={Boolean(fieldErrors.password)}
              aria-describedby={isRegister ? 'password-hint' : fieldErrors.password ? 'password-error' : undefined}
              value={password}
              onChange={(event) => {
                setPassword(event.target.value)
                setFieldErrors((current) => ({ ...current, password: undefined }))
                setError('')
              }}
              placeholder="Mínimo de 8 caracteres"
            />
            {fieldErrors.password ? (
              <small id="password-error" className="auth-field-error">{fieldErrors.password}</small>
            ) : isRegister ? (
              <small id="password-hint" className="auth-field-hint">
                {passwordLength === 0
                  ? 'Use pelo menos 8 caracteres.'
                  : passwordLength < 8
                    ? `Faltam ${8 - passwordLength} caracteres para o mínimo.`
                    : 'Tamanho mínimo atingido. Evite senhas comuns ou parecidas com seus dados.'}
              </small>
            ) : null}
          </label>
          {error && <p className="form-error" role="alert">{error}</p>}
          <button className="button-primary auth-submit" disabled={submitting}>
            {submitting
              ? 'Aguarde...'
              : isRegister
                ? 'Criar conta gratuita'
                : 'Entrar na plataforma'}
            <ArrowRight size={16} />
          </button>
        </form>
        <p className="auth-toggle">
          {isRegister ? 'Já tem uma conta?' : 'Ainda não tem uma conta?'}{' '}
          <button
            type="button"
            onClick={() => {
              setIsRegister((value) => !value)
              setError('')
              setFieldErrors({})
            }}
          >
            {isRegister ? 'Fazer login' : 'Criar conta'}
          </button>
        </p>
        <div className="auth-assurance">
          <span><ShieldCheck size={15} /> Ambiente seguro</span>
          <span><BarChart3 size={15} /> Dados simulados</span>
        </div>
      </section>
      <aside className="auth-art" aria-hidden="true">
        <div className="auth-art-grid" />
        <div className="art-glow" />
        <div className="art-chart">
          <div className="art-chart-label">FTI10 · SIMULADO</div>
          <strong>12.480 <small>pts</small></strong>
          <span className="art-chart-change">+1,24% hoje</span>
          <svg viewBox="0 0 520 210" role="presentation">
            <defs>
              <linearGradient id="chartFill" x1="0" x2="0" y1="0" y2="1">
                <stop offset="0%" stopColor="#10E3A0" stopOpacity=".22" />
                <stop offset="100%" stopColor="#10E3A0" stopOpacity="0" />
              </linearGradient>
            </defs>
            <path
              d="M0 174 C36 170 46 153 72 158 S112 135 140 145 S178 112 205 124 S246 103 274 111 S310 85 338 92 S378 63 406 74 S444 43 470 53 S498 22 520 15 V210 H0Z"
              fill="url(#chartFill)"
            />
            <path
              d="M0 174 C36 170 46 153 72 158 S112 135 140 145 S178 112 205 124 S246 103 274 111 S310 85 338 92 S378 63 406 74 S444 43 470 53 S498 22 520 15"
              fill="none"
              stroke="#10E3A0"
              strokeWidth="2"
            />
          </svg>
        </div>
        <p className="art-caption">Aprenda investindo. Sem arriscar.</p>
      </aside>
    </main>
  )
}
