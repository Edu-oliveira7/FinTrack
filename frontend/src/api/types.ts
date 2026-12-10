export type MarketAsset = {
  ticker: string
  name: string
  sector: string
  initial_price: string
  current_price: string
  opening_price: string
  daily_change_pct: string
}

export type MarketOverview = {
  as_of: string
  fti10: string
  assets: MarketAsset[]
  top_gainers: MarketAsset[]
  top_losers: MarketAsset[]
}

export type Position = {
  ticker: string
  name: string
  quantity: string
  average_price: string
  current_price: string
  market_value: string
  unrealized_profit: string
  unrealized_profit_pct: string
  allocation_pct: string
}

export type Portfolio = {
  cash_balance: string
  positions_value: string
  total_value: string
  unrealized_profit: string
  realized_profit: string
  positions: Position[]
}

export type PerformancePoint = {
  time: string
  value: string
}

export type Transaction = {
  id: number
  ticker: string
  side: 'BUY' | 'SELL'
  quantity: string
  price: string
  fee: string
  realized_profit: string
  executed_at: string
}

export type PriceAlert = {
  id: number
  ticker: string
  condition: 'GTE' | 'LTE'
  target_price: string
  triggered: boolean
  created_at: string
  triggered_at: string | null
}

export type Candle = {
  time: string
  open: string
  high: string
  low: string
  close: string
}

export type AssetDetail = MarketAsset
