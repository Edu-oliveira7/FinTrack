import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { PerformancePoint } from '../api/types'
import { currency, dateTime } from '../utils/format'

export default function MarketAreaChart({
  data,
}: {
  data: PerformancePoint[]
}) {
  const chartData = data.map((point) => ({
    time: point.time,
    value: Number(point.value),
  }))

  if (!chartData.length) {
    return (
      <div className="chart-empty">
        <span className="chart-empty-icon">↗</span>
        <strong>A evolução aparecerá após suas primeiras operações</strong>
        <span>Seus snapshots são registrados a cada operação simulada.</span>
      </div>
    )
  }

  return (
    <ResponsiveContainer width="100%" height="100%">
      <AreaChart data={chartData} margin={{ top: 12, right: 8, left: 2, bottom: 0 }}>
        <defs>
          <linearGradient id="portfolio-fill" x1="0" x2="0" y1="0" y2="1">
            <stop offset="0%" stopColor="#10e3a0" stopOpacity={0.19} />
            <stop offset="95%" stopColor="#10e3a0" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid stroke="#232936" strokeDasharray="3 5" vertical={false} />
        <XAxis
          dataKey="time"
          tickFormatter={(value: string) =>
            new Date(value).toLocaleDateString('pt-BR', { day: '2-digit', month: 'short' })
          }
          tick={{ fill: '#778196', fontSize: 10 }}
          axisLine={false}
          tickLine={false}
          minTickGap={28}
        />
        <YAxis
          tickFormatter={(value: number) =>
            new Intl.NumberFormat('pt-BR', {
              notation: 'compact',
              maximumFractionDigits: 1,
            }).format(value)
          }
          tick={{ fill: '#778196', fontSize: 10, fontFamily: 'var(--mono)' }}
          axisLine={false}
          tickLine={false}
          width={42}
        />
        <Tooltip
          contentStyle={{
            background: '#181d29',
            border: '1px solid #323a4b',
            borderRadius: 8,
            color: '#f1f5f9',
            fontSize: 11,
          }}
          labelFormatter={(value) => dateTime(String(value))}
          formatter={(value) => [currency(Number(value)), 'Patrimônio']}
        />
        <Area
          type="monotone"
          dataKey="value"
          stroke="#10e3a0"
          strokeWidth={2}
          fill="url(#portfolio-fill)"
          activeDot={{ r: 4, fill: '#10e3a0', stroke: '#0b0e14', strokeWidth: 2 }}
        />
      </AreaChart>
    </ResponsiveContainer>
  )
}
