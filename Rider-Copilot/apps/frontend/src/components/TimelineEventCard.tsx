import type { RiderRouteResponse, SuggestionFeedbackResponse, TriggerEvent } from '../types/rider'

type TimelineItem = {
  id: string
  at: string
  type: 'EVENT_REPORTED' | 'REPLAN_TRIGGERED' | 'ROUTE_UPDATED' | 'SUGGESTION_FEEDBACK' | 'QUICK_REPLAN_REQUESTED'
  payload: unknown
}

interface Props {
  item: TimelineItem
  expanded: boolean
  onToggle: (id: string) => void
}

export function TimelineEventCard({ item, expanded, onToggle }: Props) {
  const payload = item.payload as Record<string, unknown>
  const routePayload = item.payload as RiderRouteResponse
  const triggerPayload = item.payload as TriggerEvent
  const feedbackPayload = item.payload as SuggestionFeedbackResponse

  return (
    <div className="rounded border border-slate-200 p-3">
      <div className="flex items-center justify-between gap-3">
        <div className="font-medium">{item.at} · {item.type}</div>
        <button
          type="button"
          className="rounded border border-slate-300 px-2 py-1 text-xs text-slate-700"
          onClick={() => onToggle(item.id)}
        >
          {expanded ? '收起详情' : '展开详情'}
        </button>
      </div>
      {item.type === 'EVENT_REPORTED' && (
        <div className="text-slate-600">
          事件 {String(payload?.event_type ?? '-')} / 策略 {String(payload?.recommended_strategy ?? '-')}
        </div>
      )}
      {item.type === 'REPLAN_TRIGGERED' && (
        <div className="text-slate-600">
          订单 {triggerPayload?.order_id ?? '-'} / 严重度 {triggerPayload?.severity ?? '-'} / 策略 {triggerPayload?.recommended_strategy ?? '-'}
        </div>
      )}
      {item.type === 'ROUTE_UPDATED' && (
        <div className="text-slate-600">
          路线 {routePayload?.route_id ?? '-'} / 变化 {routePayload?.replan_diff_summary?.changed_count ?? 0}
        </div>
      )}
      {item.type === 'SUGGESTION_FEEDBACK' && (
        <div className="text-slate-600">
          建议反馈 {feedbackPayload?.action ?? '-'} / 路线 {feedbackPayload?.route_id ?? '-'}
        </div>
      )}
      {item.type === 'QUICK_REPLAN_REQUESTED' && (
        <div className="text-slate-600">
          已请求轻量重规划 / 订单 {String(payload?.order_id ?? '-')} / 事件 {String(payload?.event_id ?? '-')}
        </div>
      )}
      {expanded && item.type === 'ROUTE_UPDATED' && (
        <div className="mt-2 space-y-2 text-xs">
          {routePayload?.trigger_event && (
            <div className="rounded border border-amber-200 bg-amber-50 p-2">
              触发：{routePayload.trigger_event.event_type ?? '-'} /
              订单 {routePayload.trigger_event.order_id ?? '-'} /
              策略 {routePayload.trigger_event.recommended_strategy ?? '-'}
            </div>
          )}
          <div className="rounded border border-slate-200 p-2">
            变化 {routePayload?.replan_diff_summary?.changed_count ?? 0}，
            新增 {routePayload?.replan_diff_summary?.inserted_count ?? 0}，
            删除 {routePayload?.replan_diff_summary?.dropped_count ?? 0}
          </div>
          {routePayload?.changed_steps && routePayload.changed_steps.length > 0 && (
            <div className="rounded border border-slate-200 p-2">
              改变步骤：{routePayload.changed_steps.slice(0, 3).map(s => s.order_id).join(', ')}
            </div>
          )}
          {routePayload?.inserted_steps && routePayload.inserted_steps.length > 0 && (
            <div className="rounded border border-emerald-200 bg-emerald-50 p-2">
              新增订单：{routePayload.inserted_steps.slice(0, 3).map(s => s.order_id).join(', ')}
            </div>
          )}
          {routePayload?.dropped_steps && routePayload.dropped_steps.length > 0 && (
            <div className="rounded border border-rose-200 bg-rose-50 p-2">
              删除订单：{routePayload.dropped_steps.slice(0, 3).map(s => s.order_id).join(', ')}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
