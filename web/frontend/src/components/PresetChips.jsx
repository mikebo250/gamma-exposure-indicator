import { useState } from 'react'
import './PresetChips.css'

export default function PresetChips({ presets, editMode, onSelect, onRemove, onAdd }) {
  const [input, setInput] = useState('')

  const handleAdd = () => {
    const t = input.trim().toUpperCase()
    if (t && !presets.includes(t)) {
      onAdd(t)
      setInput('')
    }
  }

  return (
    <div className="chips">
      {presets.map(t => (
        <div key={t} className={`chip-wrap${editMode ? ' editing' : ''}`}>
          <button
            className="chip"
            onClick={() => !editMode && onSelect(t)}
          >
            {t}
          </button>
          {editMode && (
            <button className="chip-remove" onClick={() => onRemove(t)}>✕</button>
          )}
        </div>
      ))}

      {editMode && (
        <div className="chip-add-row">
          <input
            className="chip-input"
            value={input}
            onChange={e => setInput(e.target.value.toUpperCase())}
            onKeyDown={e => e.key === 'Enter' && handleAdd()}
            placeholder="Add ticker…"
            maxLength={10}
          />
          <button className="chip-add-btn" onClick={handleAdd}>+</button>
        </div>
      )}
    </div>
  )
}
