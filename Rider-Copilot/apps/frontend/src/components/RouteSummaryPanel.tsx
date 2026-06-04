import type { RiderRouteResponse } from '../types/rider'

interface Props {
  route: RiderRouteResponse | null
  selectedStepOrder?: number | null
  onSelectStep?: (stepOrder: number) => void
}

export function RouteSummaryPanel({ route, selectedStepOrder = null, onSelectStep }: Props) {
  const changedSteps = route?.changed_steps ?? []
  const insertedSteps = route?.inserted_steps ?? []
  const droppedSteps = route?.dropped_steps ?? []

  return (
    <>
      <div className="rounded-2xl bg-white p-5 shadow-sm">
        <h2 className="font-medium text-slate-800">当前路线步骤</h2>
        <div className="mt-3 space-y-2 text-sm">
          {route?.steps?.map((s) => {
            const active = selectedStepOrder === s.step_order
            return (
              <button
                key={`${s.step_order}-${s.order_id}`}
                type="button"
                onClick={() => onSelectStep?.(s.step_order)}
                className={`w-full rounded border p-3 text-left ${active ? 'border-indigo-300 bg-indigo-50' : 'border-slate-200'} ${onSelectStep ? 'cursor-pointer' : 'cursor-default'}`}
              >
                <div>#{s.step_order} {s.action} {s.order_id} @ {s.location_name}</div>
                <div>ETA {s.eta_minutes} 分钟 / 风险 {s.risk_level}</div>
                <div className="text-slate-500">{s.reason}</div>
              </button>
            )
          }) ?? <div className="text-slate-500">尚未生成路线</div>}
        </div>
      </div>

      <div className="rounded-2xl bg-white p-5 shadow-sm">
        <h2 className="font-medium text-slate-800">重规划变化摘要</h2>
        {route?.replan_diff_summary ? (
          <div className="mt-3 space-y-3 text-sm">
            {route?.trigger_event && (
              <div className="rounded border border-amber-200 bg-amber-50 p-3">
                <div className="font-medium text-amber-900">触发事件</div>
                <div className="mt-1">
                  {route.trigger_event.event_type} / 订单 {route.trigger_event.order_id}
                </div>
                <div>
                  严重度 {route.trigger_event.severity} / 策略 {route.trigger_event.recommended_strategy}
                </div>
                {route.trigger_event.delay_minutes !== null && route.trigger_event.delay_minutes !== undefined && (
                  <div>延迟分钟 {route.trigger_event.delay_minutes}</div>
                )}
                <div className="text-slate-600">{route.trigger_event.message}</div>
              </div>
            )}
            <div className="rounded border border-slate-200 p-3">
              变化步骤：{route.replan_diff_summary.changed_count}，
              新增步骤：{route.replan_diff_summary.inserted_count}，
              删除步骤：{route.replan_diff_summary.dropped_count}
            </div>
            {changedSteps.length > 0 && (
              <div className="space-y-2">
                {changedSteps.map((c) => (
                  <div key={`${c.order_id}-${c.from_step_order}-${c.to_step_order}`} className="rounded border border-slate-200 p-3">
                    <div>订单 {c.order_id}: #{c.from_step_order} → #{c.to_step_order}</div>
                    <div>动作 {c.from_action} → {c.to_action} / 地点 {c.from_location_name} → {c.to_location_name}</div>
                    <div>ETA {c.from_eta_minutes} → {c.to_eta_minutes} / 风险 {c.from_risk_level} → {c.to_risk_level}</div>
                  </div>
                ))}
              </div>
            )}
            {insertedSteps.length > 0 && (
              <div className="rounded border border-emerald-200 bg-emerald-50 p-3">
                新增订单：{insertedSteps.map((s) => s.order_id).join(', ')}
              </div>
            )}
            {droppedSteps.length > 0 && (
              <div className="rounded border border-rose-200 bg-rose-50 p-3">
                移除订单：{droppedSteps.map((s) => s.order_id).join(', ')}
              </div>
            )}
          </div>
        ) : (
          <div className="mt-3 text-sm text-slate-500">暂无重规划差异，先触发一次异常重规划。</div>
        )}
      </div>
    </>
  )
}
