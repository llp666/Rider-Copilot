export type SeverityLevel = 'low' | 'medium' | 'high'

export interface RiderOrder {
  order_id: string
  rider_id?: string
  merchant_name: string
  pickup_location_name?: string
  delivery_location_name?: string
  estimated_ready_in_minutes?: number
  promise_delivery_in_minutes?: number
  status: string
  /** 由编排器风险模块评估 */
  risk_level?: string
  promise_delivery_time?: string
  estimated_ready_time?: string
}

export interface RiskOrderBrief {
  order_id: string
  risk_level: string
  reason?: string
}

export interface RecentEventSummary {
  event_id: string
  event_type: string
  order_id: string
  severity: SeverityLevel
  recommended_strategy: string
  delay_minutes?: number | null
  message: string
  created_at: string
}

export interface RiderTasksResponse {
  rider_id: string
  orders: RiderOrder[]
  recent_events?: RecentEventSummary[]
  recent_feedbacks?: SuggestionFeedbackResponse[]
}

export interface TriggerEvent {
  event_id: string
  event_type: string
  order_id: string
  message: string
  severity: SeverityLevel
  recommended_strategy: string
  delay_minutes?: number | null
  understanding_evidence?: string[]
  historical_context?: {
    hit_count?: number
    similarity?: number
    last_strategy?: string
    last_severity?: string
    last_delay_minutes?: number | null
    source_message?: string
  }
  created_at: string
}

export interface RouteStep {
  step_order: number
  action: string
  order_id: string
  location_name: string
  eta_minutes: number
  risk_level: string
  reason: string
  /** 经度（WGS 近似；演示数据来自编排器 mock） */
  longitude?: number | null
  /** 纬度 */
  latitude?: number | null
}

export interface RouteChangedStep {
  order_id: string
  from_step_order: number
  to_step_order: number
  from_action: string
  to_action: string
  from_location_name: string
  to_location_name: string
  from_eta_minutes: number
  to_eta_minutes: number
  from_risk_level: string
  to_risk_level: string
}

export interface RouteBriefStep {
  order_id: string
}

export interface ReplanDiffSummary {
  changed_count: number
  inserted_count: number
  dropped_count: number
}

export interface RiderRouteResponse {
  route_id: string
  status?: string
  next_action?: string
  next_location?: string
  /** Agent 可读解释（README 7.4） */
  decision_reason?: string
  risk_orders?: RiskOrderBrief[]
  replan_strategy?: string
  replan_reason?: string
  sop_context?: string
  steps: RouteStep[]
  changed_steps?: RouteChangedStep[]
  inserted_steps?: RouteBriefStep[]
  dropped_steps?: RouteBriefStep[]
  replan_diff_summary?: ReplanDiffSummary
  trigger_event?: TriggerEvent
}

export interface EventUnderstanding {
  resolved_event_type?: string
  original_event_type?: string
  recognition_confidence?: number
  recognized_from_custom?: boolean
  candidate_scores?: Array<{ event_type: string; score: number }>
  severity: SeverityLevel
  recommended_strategy: string
  delay_minutes: number | null
  evidence: string[]
  need_sop: boolean
  sop_context: string
}

export interface RiderEventReportResponse {
  event_id: string
  original_event_type?: string
  resolved_event_type?: string
  recognition_confidence?: number
  recognized_from_custom?: boolean
  candidate_scores?: Array<{ event_type: string; score: number }>
  need_replan: boolean
  need_sop?: boolean
  message: string
  sop_context?: string
  severity?: SeverityLevel
  recommended_strategy?: string
  delay_minutes?: number | null
  understanding_evidence?: string[]
}

export interface RiderOrderInsertResponse {
  inserted: boolean
  order_id?: string
  reason?: string
}

export interface TimelineEvent {
  id: string
  at: string
  type: 'EVENT_REPORTED' | 'REPLAN_TRIGGERED' | 'ROUTE_UPDATED' | 'SUGGESTION_FEEDBACK' | 'QUICK_REPLAN_REQUESTED'
  payload: unknown
}

export type SuggestionFeedbackAction = 'ACKNOWLEDGE' | 'IGNORE' | 'REPORT_ISSUE'

export interface SuggestionFeedbackResponse {
  status: 'accepted'
  feedback_id: string
  rider_id: string
  route_id: string
  action: SuggestionFeedbackAction
  reason: string
  created_at: string
  strategy_hint?: string
  suggest_replan?: boolean
}

export interface QuickReplanRequestedPayload {
  rider_id: string
  order_id: string
  reason: string
  event_id: string
  event_type: 'ROUTE_DEVIATED'
  created_at: string
}

export interface QuickReplanResponse {
  status: 'replanned'
  quick_replan: QuickReplanRequestedPayload
  route: RiderRouteResponse
}

export interface ReasoningStartedPayload {
  trace_id: string
  scenario: string
  route_id: string
}

export interface ReasoningStepPayload {
  trace_id: string
  route_id: string
  index: number
  text: string
}

export interface ReasoningTokenPayload {
  trace_id: string
  route_id: string
  index: number
  chunk_index: number
  chunk: string
}

export interface ReasoningCompletedPayload {
  trace_id: string
  route_id: string
  steps: number
}

export type ToastLevel = 'success' | 'warn' | 'error'

export interface ToastMessage {
  id: string
  level: ToastLevel
  text: string
}
