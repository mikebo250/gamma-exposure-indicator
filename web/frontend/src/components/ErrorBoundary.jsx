import { Component } from 'react'

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { error: null }
  }

  static getDerivedStateFromError(error) {
    return { error }
  }

  componentDidCatch(error, info) {
    console.error('GEX render error:', error, info)
  }

  render() {
    if (this.state.error) {
      return (
        <div style={{
          padding: '24px', color: '#f87171',
          background: '#1e2736', borderRadius: '8px',
          fontFamily: 'Consolas, monospace', fontSize: '13px',
        }}>
          <div style={{ fontWeight: 700, marginBottom: 8 }}>Chart render error:</div>
          <pre style={{ whiteSpace: 'pre-wrap', wordBreak: 'break-all' }}>
            {this.state.error.message}
          </pre>
          <button
            onClick={() => this.setState({ error: null })}
            style={{ marginTop: 12, padding: '6px 14px', cursor: 'pointer',
              background: '#3b82f6', color: '#fff', border: 'none', borderRadius: 6 }}
          >
            Retry
          </button>
        </div>
      )
    }
    return this.props.children
  }
}
