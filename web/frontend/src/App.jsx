import { useState, useEffect, useCallback } from 'react'
import TickerForm from './components/TickerForm'
import PresetChips from './components/PresetChips'
import GEXChart from './components/GEXChart'
import MetricsPanel from './components/MetricsPanel'
import ErrorBoundary from './components/ErrorBoundary'
import './App.css'

const API = ''  // same origin in production; vite proxy handles /api in dev

async function startJob(payload) {
  const res = await fetch(`${API}/api/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

async function fetchJob(jobId) {
  const res = await fetch(`${API}/api/job/${jobId}`)
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

async function fetchPresets() {
  const res = await fetch(`${API}/api/presets`)
  if (!res.ok) throw new Error(`Presets fetch failed: ${res.status}`)
  return res.json()
}

export default function App() {
  const [presets, setPresets] = useState([])
  const [editMode, setEditMode] = useState(false)
  const [ticker, setTicker] = useState('')
  const [options, setOptions] = useState({
    expiration_type: 'all',
    expiration_month: 'all',
    split_visualization: false,
    parse_only_zero_dte: false,
    calc_flip_point: true,
  })

  const [jobId, setJobId] = useState(null)
  const [jobStatus, setJobStatus] = useState('idle')   // idle | pending | running | done | error
  const [result, setResult] = useState(null)
  const [errorMsg, setErrorMsg] = useState('')

  useEffect(() => {
    fetchPresets()
      .then(d => setPresets(d.presets || []))
      .catch(() => setPresets([]))
  }, [])

  const savePresets = useCallback(async (newList) => {
    setPresets(newList)
    await fetch(`${API}/api/presets`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ presets: newList }),
    }).catch(() => {})
  }, [])

  // Poll while a job is in flight
  useEffect(() => {
    if (!jobId || jobStatus === 'done' || jobStatus === 'error' || jobStatus === 'idle') return
    const timer = setInterval(async () => {
      try {
        const job = await fetchJob(jobId)
        setJobStatus(job.status)
        if (job.status === 'done') {
          setResult(job.result)
        } else if (job.status === 'error') {
          setErrorMsg(job.error || 'Unknown error')
        }
      } catch (e) {
        setErrorMsg(e.message || 'Cannot reach the API — is uvicorn running?')
        setJobStatus('error')
      }
    }, 2000)
    return () => clearInterval(timer)
  }, [jobId, jobStatus])

  const handleAnalyze = useCallback(async () => {
    if (!ticker.trim()) return
    setResult(null)
    setErrorMsg('')
    setJobStatus('pending')
    try {
      const { job_id } = await startJob({ ticker: ticker.trim().toUpperCase(), ...options })
      setJobId(job_id)
    } catch (e) {
      setErrorMsg(e.message || 'Cannot reach the API — is uvicorn running?')
      setJobStatus('error')
    }
  }, [ticker, options])

  const isLoading = jobStatus === 'pending' || jobStatus === 'running'

  return (
    <div className="app">
      <header className="app-header">
        <div className="app-header-title">
          <span className="app-header-logo">GEX</span>
          <div>
            <div className="app-header-name">Gamma Exposure Indicator</div>
            <div className="app-header-sub">Options GEX Analysis · CBOE Real-Time Data</div>
          </div>
        </div>
      </header>

      <div className="app-body">
        <aside className="sidebar">
          <section className="sidebar-section">
            <div className="section-label-row">
              <div className="section-label">QUICK ADD</div>
              <button className="edit-toggle" onClick={() => setEditMode(m => !m)}>
                {editMode ? 'Done' : 'Edit'}
              </button>
            </div>
            <PresetChips
              presets={presets}
              editMode={editMode}
              onSelect={setTicker}
              onRemove={t => savePresets(presets.filter(p => p !== t))}
              onAdd={t => savePresets([...presets, t])}
            />
          </section>

          <section className="sidebar-section">
            <div className="section-label">TICKER</div>
            <TickerForm
              ticker={ticker}
              options={options}
              onTickerChange={setTicker}
              onOptionsChange={setOptions}
              onAnalyze={handleAnalyze}
              isLoading={isLoading}
            />
          </section>

          {jobStatus !== 'idle' && (
            <div className={`status-badge status-${jobStatus}`}>
              {jobStatus === 'pending' && '⏳ Queued…'}
              {jobStatus === 'running' && '⚙️ Downloading & calculating…'}
              {jobStatus === 'done'    && `✅ Done — ${result?.ticker}`}
              {jobStatus === 'error'   && `❌ ${errorMsg}`}
            </div>
          )}
        </aside>

        <main className="main-content">
          {result ? (
            <>
              <div className="chart-wrap">
                <ErrorBoundary>
                  <GEXChart chartJson={result.chart_json} />
                </ErrorBoundary>
              </div>
              <ErrorBoundary>
                <MetricsPanel result={result} />
              </ErrorBoundary>
            </>
          ) : (
            <div className="placeholder">
              {isLoading
                ? <LoadingSpinner ticker={ticker} />
                : <EmptyState />}
            </div>
          )}
        </main>
      </div>
    </div>
  )
}

function LoadingSpinner({ ticker }) {
  return (
    <div className="loading">
      <div className="spinner" />
      <div className="loading-text">Fetching {ticker} options data from CBOE…</div>
      <div className="loading-sub">This takes 15–30 seconds</div>
    </div>
  )
}

function EmptyState() {
  return (
    <div className="empty-state">
      <div className="empty-icon">📊</div>
      <div className="empty-title">Select a ticker and click Analyze</div>
      <div className="empty-sub">Interactive gamma exposure chart will appear here</div>
    </div>
  )
}
