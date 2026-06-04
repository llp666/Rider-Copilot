import type { RiderRouteResponse, SuggestionFeedbackAction } from '../types/rider'

interface Props {
  route: RiderRouteResponse | null
  onFeedback?: (action: SuggestionFeedbackAction) => void
  isSubmittingFeedback?: boolean
}

function hasReplanDiff(route: RiderRouteResponse): boolean {
  const d = route.replan_diff_summary
  if (!d) return false
  return d.changed_count > 0 || d.inserted_count > 0 || d.dropped_count > 0
}

export function AgentSuggestionCard({ route, onFeedback, isSubmittingFeedback = false }: Props) {
  if (!route?.steps?.length) {
    return (
      <div className="rounded-2xl bg-white p-5 shadow-sm">
        <h2 className="font-medium text-slate-800">Agent 建议</h2>
        <p className="mt-3 text-sm text-slate-500">生成路线后将展示下一步建议与原因。</p>
      </div>
    )
  }

  const headline =
    route.next_action && route.next_location
      ? `下一步：${route.next_action} — ${route.next_location}`
      : route.next_action
        ? `下一步：${route.next_action}`
        : '执行建议'

  const replanned = Boolean(route.trigger_event) || hasReplanDiff(route)

  return (
    <div className="rounded-2xl border border-indigo-100 bg-gradient-to-b from-indigo-50/80 to-white p-5 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h2 className="font-medium text-indigo-950">Agent 建议</h2>
        {replanned && (
          <span className="rounded-full bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-900">
            已重规划
          </span>
        )}
      </div>
      <p className="mt-3 text-sm font-medium text-slate-900">{headline}</p>
      {route.decision_reason && (
        <div className="mt-3 text-sm text-slate-700">
          <span className="font-medium text-slate-800">原因：</span>
          {route.decision_reason}
        </div>
      )}
      {route.risk_orders && route.risk_orders.length > 0 && (
        <div className="mt-3 rounded-lg border border-rose-100 bg-rose-50/80 p-3 text-sm">
          <div className="font-medium text-rose-900">风险订单</div>
          <ul className="mt-2 list-inside list-disc space-y-1 text-rose-950">
            {route.risk_orders.map((r) => (
              <li key={r.order_id}>
                {r.order_id} — {r.risk_level}
                {r.reason ? `（${r.reason}）` : ''}
              </li>
            ))}
          </ul>
        </div>
      )}
      {route.sop_context ? (
        <div className="mt-3 rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-700">
          <span className="font-medium text-slate-800">SOP 参考：</span>
          {route.sop_context}
        </div>
      ) : null}
      <div className="mt-4 flex flex-wrap gap-2">
        <button
          type="button"
          className="rounded bg-indigo-600 px-3 py-2 text-sm text-white disabled:cursor-not-allowed disabled:opacity-60"
          onClick={() => onFeedback?.('ACKNOWLEDGE')}
          disabled={isSubmittingFeedback}
        >
          {isSubmittingFeedback ? '提交中...' : '确认建议'}
        </button>
        <button
          type="button"
          className="rounded border border-slate-300 bg-white px-3 py-2 text-sm text-slate-800 disabled:cursor-not-allowed disabled:opacity-60"
          onClick={() => onFeedback?.('IGNORE')}
          disabled={isSubmittingFeedback}
        >
          忽略建议
        </button>
        <button
          type="button"
          className="rounded border border-rose-300 bg-rose-50 px-3 py-2 text-sm text-rose-800 disabled:cursor-not-allowed disabled:opacity-60"
          onClick={() => onFeedback?.('REPORT_ISSUE')}
          disabled={isSubmittingFeedback}
        >
          反馈问题
        </button>
        <a
          className="rounded border border-slate-300 bg-white px-3 py-2 text-sm text-slate-800"
          href="#event"
        >
          上报异常
        </a>
      </div>
    </div>
  )
}
