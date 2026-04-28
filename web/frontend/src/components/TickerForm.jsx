import './TickerForm.css'

const EXP_TYPES = ['all', 'standard', 'weekly', 'monthly', 'quarterly']

export default function TickerForm({ ticker, options, onTickerChange, onOptionsChange, onAnalyze, isLoading }) {
  const set = (key, val) => onOptionsChange(prev => ({ ...prev, [key]: val }))

  return (
    <div className="ticker-form">
      <input
        className="ticker-input"
        type="text"
        placeholder="e.g. AAPL, SPX, TSLA"
        value={ticker}
        onChange={e => onTickerChange(e.target.value.toUpperCase())}
        onKeyDown={e => e.key === 'Enter' && onAnalyze()}
      />

      <div className="form-row">
        <label className="form-label">Expiration type</label>
        <select
          className="form-select"
          value={options.expiration_type}
          onChange={e => set('expiration_type', e.target.value)}
        >
          {EXP_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
        </select>
      </div>

      <label className="checkbox-row">
        <input
          type="checkbox"
          checked={options.calc_flip_point}
          onChange={e => set('calc_flip_point', e.target.checked)}
        />
        <span>Calculate Gamma Flip Point</span>
      </label>
      <label className="checkbox-row">
        <input
          type="checkbox"
          checked={options.parse_only_zero_dte}
          onChange={e => set('parse_only_zero_dte', e.target.checked)}
        />
        <span>Zero DTE only (0DTE)</span>
      </label>
      <label className="checkbox-row">
        <input
          type="checkbox"
          checked={options.split_visualization}
          onChange={e => set('split_visualization', e.target.checked)}
        />
        <span>Split Calls / Puts bars</span>
      </label>

      <button
        className="analyze-btn"
        onClick={onAnalyze}
        disabled={isLoading || !ticker.trim()}
      >
        {isLoading ? 'Analyzing…' : 'Analyze'}
      </button>
    </div>
  )
}
