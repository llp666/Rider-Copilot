import axios from 'axios'
import type {
  QuickReplanResponse,
  RiderEventReportResponse,
  RiderOrderInsertResponse,
  RiderRouteResponse,
  RiderTasksResponse,
  SuggestionFeedbackAction,
  SuggestionFeedbackResponse,
} from '../types/rider'

const riderHttp = axios.create({ baseURL: '/api', timeout: 30_000 })

export const riderApi = {
  getRiderTasks: (riderId: string): Promise<RiderTasksResponse> =>
    riderHttp.get<RiderTasksResponse>(`/rider/${riderId}/tasks`).then(r => r.data),

  reportRiderEvent: (payload: {
    rider_id: string
    order_id: string
    event_type: string
    message: string
  }): Promise<RiderEventReportResponse> =>
    riderHttp.post<RiderEventReportResponse>('/event/report', payload).then(r => r.data),

  planRiderRoute: (riderId: string): Promise<RiderRouteResponse> =>
    riderHttp.post<RiderRouteResponse>('/route/plan', { rider_id: riderId }).then(r => r.data),

  replanRiderRoute: (riderId: string, eventId: string): Promise<RiderRouteResponse> =>
    riderHttp
      .post<RiderRouteResponse>('/route/replan', { rider_id: riderId, event_id: eventId })
      .then(r => r.data),

  insertRiderOrder: (payload: {
    rider_id: string
    order_id: string
    merchant_name: string
    pickup_location_name: string
    delivery_location_name: string
    estimated_ready_in_minutes?: number
    promise_delivery_in_minutes?: number
  }): Promise<RiderOrderInsertResponse> =>
    riderHttp.post<RiderOrderInsertResponse>('/order/insert', payload).then(r => r.data),

  updateRiderLocation: (payload: { rider_id: string; lat: number; lng: number }): Promise<unknown> =>
    riderHttp.post('/rider/location', payload).then(r => r.data),

  sendSuggestionFeedback: (payload: {
    rider_id: string
    route_id: string
    action: SuggestionFeedbackAction
    reason?: string
  }): Promise<SuggestionFeedbackResponse> =>
    riderHttp.post<SuggestionFeedbackResponse>('/suggestion/feedback', payload).then(r => r.data),

  quickReplanRoute: (payload: {
    rider_id: string
    order_id: string
    reason: string
  }): Promise<QuickReplanResponse> =>
    riderHttp.post<QuickReplanResponse>('/route/quick-replan', payload).then(r => r.data),
}
