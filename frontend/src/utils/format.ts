export function currency(value: string | number) {
  const amount = typeof value === 'number' ? value : Number(value)
  return amount.toLocaleString('pt-BR', {
    style: 'currency',
    currency: 'BRL',
  })
}

export function number(value: string | number, maximumFractionDigits = 2) {
  const amount = typeof value === 'number' ? value : Number(value)
  return amount.toLocaleString('pt-BR', { maximumFractionDigits })
}

export function signedPercent(value: string | number) {
  const amount = typeof value === 'number' ? value : Number(value)
  const sign = amount > 0 ? '+' : ''
  return `${sign}${amount.toLocaleString('pt-BR', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}%`
}

export function dateTime(value: string) {
  return new Date(value).toLocaleString('pt-BR', {
    day: '2-digit',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function apiError(error: unknown) {
  const response = (error as { response?: { data?: Record<string, unknown> } }).response
  const detail = response?.data?.detail
  if (typeof detail === 'string') return detail
  if (detail && typeof detail === 'object') return JSON.stringify(detail)
  if (response?.data) return JSON.stringify(response.data)
  return 'Não foi possível carregar os dados. Verifique a conexão e tente novamente.'
}
