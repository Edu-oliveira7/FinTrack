import { useEffect, useRef } from 'react'
import {
  CandlestickSeries,
  ColorType,
  createChart,
  type CandlestickData,
  type UTCTimestamp,
} from 'lightweight-charts'
import type { Candle } from '../api/types'

export default function CandlestickChart({ candles }: { candles: Candle[] }) {
  const containerRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const container = containerRef.current
    if (!container) return

    const chart = createChart(container, {
      width: container.clientWidth,
      height: container.clientHeight || 330,
      layout: {
        background: { type: ColorType.Solid, color: '#12161f' },
        textColor: '#8a93a6',
        fontFamily: '"DM Mono", ui-monospace, monospace',
        fontSize: 10,
      },
      grid: {
        vertLines: { color: '#202632' },
        horzLines: { color: '#202632' },
      },
      rightPriceScale: { borderColor: '#323a4b' },
      timeScale: { borderColor: '#323a4b', timeVisible: true, secondsVisible: false },
      crosshair: {
        vertLine: { color: '#586274', labelBackgroundColor: '#252d3b' },
        horzLine: { color: '#586274', labelBackgroundColor: '#252d3b' },
      },
    })
    const series = chart.addSeries(CandlestickSeries, {
      upColor: '#10e3a0',
      downColor: '#ff5c7a',
      borderUpColor: '#10e3a0',
      borderDownColor: '#ff5c7a',
      wickUpColor: '#10e3a0',
      wickDownColor: '#ff5c7a',
    })
    const candleData: CandlestickData<UTCTimestamp>[] = candles.map((candle) => ({
      time: Math.floor(new Date(candle.time).getTime() / 1000) as UTCTimestamp,
      open: Number(candle.open),
      high: Number(candle.high),
      low: Number(candle.low),
      close: Number(candle.close),
    }))
    series.setData(candleData)
    chart.timeScale().fitContent()
    const resizeObserver = new ResizeObserver((entries) => {
      const { width, height } = entries[0].contentRect
      if (width > 0 && height > 0) chart.resize(width, height)
    })
    resizeObserver.observe(container)
    return () => {
      resizeObserver.disconnect()
      chart.remove()
    }
  }, [candles])

  return <div className="candlestick-chart" ref={containerRef} />
}
