export interface DashboardSummary {
  monitored_orders: number
  allocation_exceptions: number
  generation_shortages: number
  interface_failures: number
  delayed_processing: number
  active_investigations: number
  recent_investigations: RecentInvestigation[]
}

export interface RecentInvestigation {
  investigation_id: string
  status: string
  objective: string
}

export interface TraceEvent {
  investigation_id: string
  agent_name: string
  activity: string
  tool_name: string | null
  arguments: Record<string, unknown>
  status: string
  result_summary: Record<string, unknown>
  iteration: number | null
  duration_ms: number | null
  timestamp: string
}

export interface InvestigationState {
  investigation_id: string
  status: string
  objective: string
  iteration: number
  tool_calls: number
  agent_results: Record<string, unknown>
  report: Record<string, unknown>
  llm_calls?: Array<Record<string, unknown>>
  trace: TraceEvent[]
  history: Array<Record<string, unknown>>
}

export interface DatabaseHealth {
  status: string
  database: string
}
