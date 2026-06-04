import { useEffect, useRef } from 'react'
import { buildRiderWsUrl, type RealtimeMessage } from '../services/realtime'

interface UseRiderRealtimeOptions {
  riderId: string
  onEventReported: (payload: unknown) => void
  onReplanTriggered: (payload: unknown) => void
  onRouteUpdated: (payload: unknown) => void
  onSuggestionFeedback?: (payload: unknown) => void
  onQuickReplanRequested?: (payload: unknown) => void
  onReasoningStarted?: (payload: unknown) => void
  onReasoningToken?: (payload: unknown) => void
  onReasoningStep?: (payload: unknown) => void
  onReasoningCompleted?: (payload: unknown) => void
}

export function useRiderRealtime({
  riderId,
  onEventReported,
  onReplanTriggered,
  onRouteUpdated,
  onSuggestionFeedback,
  onQuickReplanRequested,
  onReasoningStarted,
  onReasoningToken,
  onReasoningStep,
  onReasoningCompleted,
}: UseRiderRealtimeOptions) {
  const retryRef = useRef<number | null>(null)
  const stoppedRef = useRef(false)
  const retryDelayRef = useRef(1500)

  useEffect(() => {
    stoppedRef.current = false
    let ws: WebSocket | null = null

    const connect = () => {
      if (stoppedRef.current) return
      if (retryRef.current !== null) {
        window.clearTimeout(retryRef.current)
        retryRef.current = null
      }
      const wsUrl = buildRiderWsUrl(riderId)
      ws = new WebSocket(wsUrl)

      ws.onopen = () => {
        retryDelayRef.current = 1500
      }

      ws.onmessage = (ev) => {
        try {
          const message = JSON.parse(ev.data) as RealtimeMessage
          if (message.type === 'EVENT_REPORTED') onEventReported(message.payload)
          if (message.type === 'REPLAN_TRIGGERED') onReplanTriggered(message.payload)
          if (message.type === 'ROUTE_UPDATED') onRouteUpdated(message.payload)
          if (message.type === 'SUGGESTION_FEEDBACK') onSuggestionFeedback?.(message.payload)
          if (message.type === 'QUICK_REPLAN_REQUESTED') onQuickReplanRequested?.(message.payload)
          if (message.type === 'REASONING_STARTED') onReasoningStarted?.(message.payload)
          if (message.type === 'REASONING_TOKEN') onReasoningToken?.(message.payload)
          if (message.type === 'REASONING_STEP') onReasoningStep?.(message.payload)
          if (message.type === 'REASONING_COMPLETED') onReasoningCompleted?.(message.payload)
        } catch {
          // no-op: ignore malformed payload
        }
      }

      ws.onclose = () => {
        if (stoppedRef.current) return
        const delay = retryDelayRef.current
        retryRef.current = window.setTimeout(connect, delay)
        retryDelayRef.current = Math.min(delay * 2, 10_000)
      }
    }

    connect()
    return () => {
      stoppedRef.current = true
      if (retryRef.current !== null) window.clearTimeout(retryRef.current)
      retryRef.current = null
      ws?.close()
    }
  }, [
    onEventReported,
    onReplanTriggered,
    onRouteUpdated,
    onSuggestionFeedback,
    onQuickReplanRequested,
    onReasoningStarted,
    onReasoningToken,
    onReasoningStep,
    onReasoningCompleted,
    riderId,
  ])
}
