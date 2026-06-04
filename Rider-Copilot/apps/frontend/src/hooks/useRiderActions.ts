import { useCallback } from 'react'
import { riderApi } from '../services/riderApi'
import type {
  EventUnderstanding,
  QuickReplanResponse,
  RiderEventReportResponse,
  RiderRouteResponse,
  RiderTasksResponse,
  SuggestionFeedbackAction,
  SuggestionFeedbackResponse,
} from '../types/rider'

interface ReportAndReplanParams {
  eventType: string
  message: string
  insertOrderId: string
  firstOrderId?: string
}

interface ReportAndReplanResult {
  status: string
  tasksData?: RiderTasksResponse
  eventUnderstanding: EventUnderstanding
  route?: RiderRouteResponse
}

export function useRiderActions(riderId: string) {
  const reloadTasks = useCallback(() => riderApi.getRiderTasks(riderId), [riderId])

  const runInitialPlan = useCallback(async (): Promise<RiderRouteResponse> => {
    return riderApi.planRiderRoute(riderId)
  }, [riderId])

  const sendSuggestionFeedback = useCallback(
    (payload: {
      routeId: string
      action: SuggestionFeedbackAction
      reason?: string
    }): Promise<SuggestionFeedbackResponse> => {
      return riderApi.sendSuggestionFeedback({
        rider_id: riderId,
        route_id: payload.routeId,
        action: payload.action,
        reason: payload.reason,
      })
    },
    [riderId],
  )

  const quickReplan = useCallback(
    (payload: { orderId: string; reason: string }): Promise<QuickReplanResponse> =>
      riderApi.quickReplanRoute({
        rider_id: riderId,
        order_id: payload.orderId,
        reason: payload.reason,
      }),
    [riderId],
  )

  const reportAndReplan = useCallback(async ({
    eventType,
    message,
    insertOrderId,
    firstOrderId,
  }: ReportAndReplanParams): Promise<ReportAndReplanResult> => {
    if (!firstOrderId) {
      throw new Error('NO_ACTIVE_ORDER')
    }
    let targetOrderId = firstOrderId
    let tasksData: RiderTasksResponse | undefined
    if (eventType === 'NEW_ORDER_INSERTED') {
      const ins = await riderApi.insertRiderOrder({
        rider_id: riderId,
        order_id: insertOrderId,
        merchant_name: '新商家',
        pickup_location_name: '新商家门店',
        delivery_location_name: '新用户地址',
        estimated_ready_in_minutes: 5,
        promise_delivery_in_minutes: 28,
      })
      if (!ins.inserted) {
        throw new Error(`INSERT_FAILED:${ins.reason ?? 'unknown'}`)
      }
      targetOrderId = insertOrderId
      tasksData = await riderApi.getRiderTasks(riderId)
    }

    const evt: RiderEventReportResponse = await riderApi.reportRiderEvent({
      rider_id: riderId,
      order_id: targetOrderId,
      event_type: eventType,
      message,
    })
    const eventUnderstanding: EventUnderstanding = {
      resolved_event_type: evt.resolved_event_type,
      original_event_type: evt.original_event_type,
      recognition_confidence: evt.recognition_confidence,
      recognized_from_custom: evt.recognized_from_custom,
      candidate_scores: evt.candidate_scores ?? [],
      severity: evt.severity ?? 'medium',
      recommended_strategy: evt.recommended_strategy ?? 'LOCAL_REPAIR',
      delay_minutes: evt.delay_minutes ?? null,
      evidence: evt.understanding_evidence ?? [],
      need_sop: !!evt.need_sop,
      sop_context: evt.sop_context ?? '',
    }
    if (evt.need_replan) {
      const route = await riderApi.replanRiderRoute(riderId, evt.event_id)
      return {
        status: '异常已上报并完成重规划',
        tasksData,
        eventUnderstanding,
        route,
      }
    }
    return {
      status: '异常已记录，无需重规划',
      tasksData,
      eventUnderstanding,
    }
  }, [riderId])

  return {
    reloadTasks,
    runInitialPlan,
    sendSuggestionFeedback,
    quickReplan,
    reportAndReplan,
  }
}
