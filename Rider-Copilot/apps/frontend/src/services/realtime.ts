export type RealtimeType =
  | 'EVENT_REPORTED'
  | 'REPLAN_TRIGGERED'
  | 'ROUTE_UPDATED'
  | 'SUGGESTION_FEEDBACK'
  | 'QUICK_REPLAN_REQUESTED'
  | 'REASONING_STARTED'
  | 'REASONING_TOKEN'
  | 'REASONING_STEP'
  | 'REASONING_COMPLETED'

export interface RealtimeMessage {
  type: RealtimeType
  payload?: unknown
}

export function buildRiderWsUrl(riderId: string): string {
  return `ws://${window.location.hostname}:8100/ws/rider/${riderId}`
}
