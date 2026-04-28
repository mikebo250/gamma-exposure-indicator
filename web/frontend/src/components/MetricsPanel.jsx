import { useState } from 'react'
import './MetricsPanel.css'

export default function MetricsPanel({ result }) {
  const [copied, setCopied] = useState(false)

  function copyPine() {
    if (!result.pine_script) return
    navigator.clipboard.writeText(result.pine_script).then(() => {
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    })
  }

  const fmt = v => (v != null && v !== '' ? Number(v).toLocaleString() : '—')

  return (
    <div className="metrics-panel">
      <div className="metrics-grid">
        <MetricCard label="CALL WALL"  value={fmt(result.call_wall_strike)} color="var(--blue)"  />
        <MetricCard label="PUT WALL"   value={fmt(result.put_wall_strike)}  color="var(--red)"   />
        <MetricCard label="FLIP POINT" value={fmt(result.flip_point)}       color="var(--amber)" />
      </div>

      <div className="level-cards">
        <LevelCard label="TOP CALLS" value={result.top_calls} color="var(--blue)" />
        <LevelCard label="TOP PUTS"  value={result.top_puts}  color="var(--red)"  />
      </div>

      {result.pine_script && (
        <div className="pine-section">
          <div className="pine-header">
            <span className="section-label">TRADINGVIEW PINE SCRIPT</span>
            <button className="copy-btn" onClick={copyPine}>
              {copied ? '✓ Copied' : 'Copy'}
            </button>
          </div>
          <pre className="pine-code">{result.pine_script}</pre>
        </div>
      )}
    </div>
  )
}

function MetricCard({ label, value, color }) {
  return (
    <div className="metric-card" style={{ '--accent': color }}>
      <div className="metric-bar" />
      <div className="metric-body">
        <div className="metric-label">{label}</div>
        <div className="metric-value">{value}</div>
      </div>
    </div>
  )
}

function LevelCard({ label, value, color }) {
  return (
    <div className="level-card" style={{ '--accent': color }}>
      <div className="metric-bar" />
      <div className="metric-body">
        <div className="metric-label">{label}</div>
        <div className="level-value">{value || '—'}</div>
      </div>
    </div>
  )
}
