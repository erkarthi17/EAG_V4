import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { apiGet, apiPost } from './api'
import type { DashboardSummary, DatabaseHealth, InvestigationState, TraceEvent } from './types'
import './App.css'

function App() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null)
  const [databaseHealth, setDatabaseHealth] = useState<DatabaseHealth | null>(null)
  const [objective, setObjective] = useState('allocation')
  const [orderId, setOrderId] = useState('SYN-ALLOC-001')
  const [interfaceId, setInterfaceId] = useState('IF-SYN-002')
  const [investigationId, setInvestigationId] = useState('')
  const [investigation, setInvestigation] = useState<InvestigationState | null>(null)
  const [trace, setTrace] = useState<TraceEvent[]>([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function refresh() {
    try {
      const [dashboard, database] = await Promise.all([
        apiGet<DashboardSummary>('/api/dashboard/summary'),
        apiGet<DatabaseHealth>('/api/health/database'),
      ])
      setSummary(dashboard)
      setDatabaseHealth(database)
      setError('')
    } catch {
      setError('FastAPI is unavailable or the configured API host is unreachable.')
    }
  }

  useEffect(() => {
    void refresh()
  }, [])

  async function loadInvestigation(id: string) {
    const [state, traceResponse] = await Promise.all([
      apiGet<InvestigationState>(`/api/investigations/${id}`),
      apiGet<{ trace: TraceEvent[] }>(`/api/investigations/${id}/trace`),
    ])
    setInvestigation(state)
    setTrace(traceResponse.trace)
  }

  async function startInvestigation(event: FormEvent) {
    event.preventDefault()
    setLoading(true)
    setError('')
    try {
      const body: Record<string, string | number> = { objective, max_iterations: 6, max_tool_calls: 12 }
      if (objective === 'allocation' || objective === 'cross-module') body.order_id = orderId
      if (objective === 'interface' || objective === 'cross-module') body.interface_header_id = interfaceId
      const created = await apiPost<{ investigation_id: string }>('/api/investigations', body)
      setInvestigationId(created.investigation_id)
      await loadInvestigation(created.investigation_id)
      await refresh()
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Investigation failed.')
    } finally {
      setLoading(false)
    }
  }

  const report = (investigation?.report ?? {}) as Record<string, unknown>
  const metrics = [
    ['Monitored orders', summary?.monitored_orders ?? 0],
    ['Allocation exceptions', summary?.allocation_exceptions ?? 0],
    ['Generation shortages', summary?.generation_shortages ?? 0],
    ['Interface failures', summary?.interface_failures ?? 0],
  ]

  return (
    <main className="console">
      <header className="topbar">
        <div><p className="eyebrow">AIPWMS / Operations</p><h1>Warehouse Investigation Console</h1></div>
        <div className={`health ${databaseHealth?.status ?? 'unknown'}`}><span />Oracle {databaseHealth?.status ?? 'checking'}</div>
      </header>

      {error && <div className="alert">{error}</div>}

      <section className="metric-grid">
        {metrics.map(([label, value]) => (
          <article className="metric" key={String(label)}><span>{label}</span><strong>{value}</strong></article>
        ))}
      </section>

      <section className="investigation-grid">
        <form className="panel form-panel" onSubmit={startInvestigation}>
          <div className="panel-heading"><div><p className="eyebrow">Control</p><h2>New investigation</h2></div></div>
          <label>Investigation type
            <select value={objective} onChange={(event) => setObjective(event.target.value)}>
              <option value="allocation">Allocation</option>
              <option value="interface">Interface</option>
              <option value="cross-module">Cross-module</option>
            </select>
          </label>
          {(objective === 'allocation' || objective === 'cross-module') && (
            <label>Order ID<input value={orderId} onChange={(event) => setOrderId(event.target.value)} /></label>
          )}
          {(objective === 'interface' || objective === 'cross-module') && (
            <label>Interface header ID<input value={interfaceId} onChange={(event) => setInterfaceId(event.target.value)} /></label>
          )}
          <button type="submit" disabled={loading}>{loading ? 'Running investigation…' : 'Start investigation'}</button>
        </form>

        <section className="panel agent-panel">
          <div className="panel-heading"><div><p className="eyebrow">Agent activity</p><h2>Execution status</h2></div>{investigation && <span className="status">{investigation.status}</span>}</div>
          {['SUPERVISOR', 'ALLOCATION_AGENT', 'INTERFACE_MONITORING_AGENT'].map((agent) => {
            const selected = trace.some((event) => event.agent_name === agent)
            return <div className="agent-row" key={agent}><span className={selected ? 'dot active' : 'dot'} /><div><strong>{agent.replaceAll('_', ' ')}</strong><small>{selected ? 'Activity recorded' : 'Idle'}</small></div></div>
          })}
        </section>
      </section>

      <section className="lower-grid">
        <section className="panel trace-panel">
          <div className="panel-heading"><div><p className="eyebrow">Audit trail</p><h2>Execution trace</h2></div>{investigationId && <code>{investigationId}</code>}</div>
          <div className="trace-list">
            {trace.length === 0 && <p className="empty">Start an investigation to view actual events.</p>}
            {trace.map((event, index) => (
              <details key={`${event.timestamp}-${index}`} open={index === trace.length - 1}>
                <summary><span className={`event-status ${event.status.toLowerCase()}`}>{event.status}</span><strong>{event.activity}</strong><small>{event.agent_name}</small></summary>
                <dl>
                  {event.tool_name && <div><dt>Tool</dt><dd>{event.tool_name}</dd></div>}
                  {event.iteration !== null && <div><dt>Iteration</dt><dd>{event.iteration}</dd></div>}
                  <div><dt>Arguments</dt><dd><pre>{JSON.stringify(event.arguments, null, 2)}</pre></dd></div>
                  <div><dt>Result</dt><dd><pre>{JSON.stringify(event.result_summary, null, 2)}</pre></dd></div>
                </dl>
              </details>
            ))}
          </div>
        </section>

        <section className="panel report-panel">
          <div className="panel-heading"><div><p className="eyebrow">Evidence</p><h2>Investigation report</h2></div></div>
          {!investigation ? <p className="empty">No report generated.</p> : (
            <div className="report">
              <h3>{String(report.summary ?? 'Investigation summary')}</h3>
              <div className="report-section"><span>Root cause</span><p>{String(report.root_cause_assessment ?? 'Not available')}</p></div>
              <div className="report-section"><span>Operational impact</span><p>{String(report.operational_impact ?? 'Not available')}</p></div>
              <div className="report-section"><span>Recovery eligibility</span><p>{JSON.stringify(report.recovery_eligibility ?? {})}</p></div>
              <div className="report-section"><span>Recommendations</span><ul>{(Array.isArray(report.recommendations) ? report.recommendations : []).map((item) => <li key={String(item)}>{String(item)}</li>)}</ul></div>
            </div>
          )}
        </section>
      </section>
    </main>
  )
}

export default App
