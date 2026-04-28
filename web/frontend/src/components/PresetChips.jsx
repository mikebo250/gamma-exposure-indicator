import './PresetChips.css'

export default function PresetChips({ presets, onSelect }) {
  return (
    <div className="chips">
      {presets.map(t => (
        <button key={t} className="chip" onClick={() => onSelect(t)}>
          {t}
        </button>
      ))}
    </div>
  )
}
