import { useEffect, useMemo, useState } from 'react'
import type { RiderRouteResponse } from '../types/rider'

interface Props {
  route: RiderRouteResponse | null
}

function actionLabel(action: string, locationName: string, orderId: string): string {
  if (action === 'DELIVER') return `送订单 ${orderId} 到 ${locationName}`
  if (action === 'PICKUP') return `去 ${locationName} 取订单 ${orderId}`
  return `${action} ${orderId} @ ${locationName}`
}

export function RouteTimeline({ route }: Props) {
  const steps = route?.steps ?? []
  const sorted = useMemo(() => [...steps].sort((a, b) => a.step_order - b.step_order), [steps])
  const [completedUpTo, setCompletedUpTo] = useState(0)

  useEffect(() => {
    setCompletedUpTo(0)
  }, [route?.route_id])

  const current = sorted.find(s => s.step_order > completedUpTo) ?? null

  if (sorted.length === 0) {
    return (
      <div className="rounded-2xl bg-white p-5 shadow-sm">
        <h2 className="font-medium text-slate-800">配送时间轴</h2>
        <p className="mt-3 text-sm text-slate-500">尚无路线步骤，请先生成规划。</p>
      </div>
    )
  }

  return (
    <div className="rounded-2xl bg-white p-5 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="font-medium text-slate-800">配送时间轴</h2>
        <button
          type="button"
          className="rounded border border-slate-300 bg-white px-2 py-1 text-xs text-slate-700 disabled:cursor-not-allowed disabled:opacity-50"
          disabled={!current}
          onClick={() => current && setCompletedUpTo(current.step_order)}
        >
          演示：完成当前步
        </button>
      </div>
      <p className="mt-1 text-xs text-slate-500">
        当前步高亮，已完成置灰（本地演示进度，非服务端状态）。
      </p>
      <div className="mt-4 space-y-0">
        {sorted.map((s, idx) => {
          const done = s.step_order <= completedUpTo
          const active = current !== null && s.step_order === current.step_order
          const last = idx === sorted.length - 1
          return (
            <div key={`${s.step_order}-${s.order_id}`} className="flex gap-3">
              <div className="flex w-5 flex-col items-center">
                <div
                  className={`mt-1.5 h-3.5 w-3.5 shrink-0 rounded-full border-2 border-white shadow ${
                    done ? 'bg-slate-300' : active ? 'bg-indigo-600' : 'bg-slate-400'
                  }`}
                />
                {!last && <div className="mt-1 w-px flex-1 bg-slate-200" />}
              </div>
              <div
                className={`mb-4 min-w-0 flex-1 rounded-lg border p-3 last:mb-0 ${
                  done
                    ? 'border-slate-100 bg-slate-50 text-slate-500'
                    : active
                      ? 'border-indigo-300 bg-indigo-50 text-slate-800'
                      : 'border-slate-200 bg-white text-slate-800'
                }`}
              >
                <div className="text-sm font-medium">
                  {idx + 1}. {actionLabel(s.action, s.location_name, s.order_id)}
                </div>
                <div className="mt-1 text-sm">预计 {s.eta_minutes} 分钟到达</div>
                <div className="mt-1 text-sm text-slate-600">{s.reason}</div>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
