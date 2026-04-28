import { useEffect, useRef } from 'react'
import Plotly from 'plotly.js-dist-min'
import './GEXChart.css'

export default function GEXChart({ chartJson }) {
  const containerRef = useRef(null)

  useEffect(() => {
    if (!containerRef.current || !chartJson) return

    let figure
    try {
      figure = JSON.parse(chartJson)
    } catch {
      return
    }

    Plotly.newPlot(
      containerRef.current,
      figure.data,
      {
        ...figure.layout,
        autosize: true,
        paper_bgcolor: '#0d1117',
        plot_bgcolor: '#0d1117',
        margin: { l: 60, r: 24, t: 70, b: 50 },
        font: { color: '#8b98a9' },
      },
      {
        responsive: true,
        displayModeBar: true,
        modeBarButtonsToRemove: ['select2d', 'lasso2d'],
        displaylogo: false,
      }
    )

    return () => {
      if (containerRef.current) Plotly.purge(containerRef.current)
    }
  }, [chartJson])

  return <div ref={containerRef} className="gex-chart" />
}
