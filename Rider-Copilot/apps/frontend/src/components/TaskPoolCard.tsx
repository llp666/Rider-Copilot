import { useMemo, useState } from 'react'
import type { RecentEventSummary, RiderOrder, SuggestionFeedbackResponse } from '../types/rider'

interface Props {
  orders: RiderOrder[]
  recentEvents: RecentEventSummary[]
  recentFeedbacks: SuggestionFeedbackResponse[]
  onQuickReplanFromHint?: (feedback: SuggestionFeedbackResponse) => void
  isQuickReplanning?: boolean
}

const STATUS_LABEL: Record<string, string> = {
  WAITING_PICKUP: '待取餐',
  PICKED_UP: '已取餐',
  DELIVERING: '配送中',
  COMPLETED: '已完成',
}

function statusLabel(status: string): string {
  return STATUS_LABEL[status] ?? status
}

function riskBadgeClass(level: string | undefined): string {
  if (level === 'high') return 'bg-rose-100 text-rose-800'
  if (level === 'medium') return 'bg-amber-100 text-amber-900'
  return 'bg-emerald-50 text-emerald-800'
}

function riskPriority(level: string | undefined): number {
  if (level === 'high') return 3
  if (level === 'medium') return 2
  return 1
}

export function TaskPoolCard({
  orders,
  recentEvents,
  recentFeedbacks,
  onQuickReplanFromHint,
  isQuickReplanning = false,
}: Props) {
  const [showAllOrders, setShowAllOrders] = useState(false)
  const ORDER_PREVIEW_COUNT = 6
  const sortedOrders = useMemo(() => {
    return [...orders].sort((a, b) => {
      const rp = riskPriority(b.risk_level) - riskPriority(a.risk_level)
      if (rp !== 0) return rp
      return (a.promise_delivery_in_minutes ?? 9999) - (b.promise_delivery_in_minutes ?? 9999)
    })
  }, [orders])
  const displayedOrders = showAllOrders ? sortedOrders : sortedOrders.slice(0, ORDER_PREVIEW_COUNT)
  const statusStats = useMemo(() => {
    return orders.reduce<Record<string, number>>((acc, o) => {
      acc[o.status] = (acc[o.status] ?? 0) + 1
      return acc
    }, {})
  }, [orders])

  return (
    <div className="rounded-2xl bg-white p-5 shadow-sm">
      <h2 className="font-medium text-slate-800">任务池</h2>
      <p className="mt-1 text-xs text-slate-500">
        订单编号、商家、地址、状态、出餐/承诺时间、风险等级（README 7.1）。
      </p>
      <div className="mt-2 flex flex-wrap gap-2 text-xs text-slate-600">
        <span className="rounded bg-slate-100 px-2 py-0.5">总数 {orders.length}</span>
        {Object.entries(statusStats).map(([status, count]) => (
          <span key={status} className="rounded bg-slate-100 px-2 py-0.5">
            {statusLabel(status)} {count}
          </span>
        ))}
      </div>
      <div className="mt-3 space-y-2 text-sm">
        {displayedOrders.map((o) => (
          <div key={o.order_id} className="rounded border border-slate-200 p-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-medium text-slate-900">{o.order_id}</span>
              <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${riskBadgeClass(o.risk_level)}`}>
                风险 {o.risk_level ?? '—'}
              </span>
            </div>
            <div className="mt-1 text-slate-700">商家：{o.merchant_name}</div>
            {o.pickup_location_name && (
              <div className="text-slate-600">取餐：{o.pickup_location_name}</div>
            )}
            {o.delivery_location_name && (
              <div className="text-slate-600">送达：{o.delivery_location_name}</div>
            )}
            <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-slate-600">
              <span>状态：{statusLabel(o.status)}</span>
              {o.estimated_ready_in_minutes !== undefined && (
                <span>预计出餐：约 {o.estimated_ready_in_minutes} 分钟</span>
              )}
              {o.promise_delivery_in_minutes !== undefined && (
                <span>承诺送达余量：{o.promise_delivery_in_minutes} 分钟</span>
              )}
            </div>
            {(o.estimated_ready_time || o.promise_delivery_time) && (
              <div className="mt-1 text-xs text-slate-500">
                {o.estimated_ready_time && <span>出餐时刻 {o.estimated_ready_time.slice(11, 19)} UTC </span>}
                {o.promise_delivery_time && <span>承诺时刻 {o.promise_delivery_time.slice(11, 19)} UTC</span>}
              </div>
            )}
          </div>
        ))}
        {sortedOrders.length > ORDER_PREVIEW_COUNT && (
          <button
            type="button"
            className="w-full rounded border border-slate-300 bg-white px-3 py-2 text-sm text-slate-700"
            onClick={() => setShowAllOrders(v => !v)}
          >
            {showAllOrders ? '收起任务列表' : `展开全部任务（+${sortedOrders.length - ORDER_PREVIEW_COUNT}）`}
          </button>
        )}
      </div>
      <div className="mt-3">
        <h3 className="text-sm font-medium text-slate-700">最近异常摘要</h3>
        {recentEvents.length === 0 ? (
          <div className="mt-2 text-sm text-slate-500">暂无异常事件</div>
        ) : (
          <div className="mt-2 space-y-2 text-sm">
            {recentEvents.map((e) => (
              <div key={e.event_id} className="rounded border border-slate-200 p-3">
                <div>{e.event_type} / 订单 {e.order_id}</div>
                <div>严重度 {e.severity} / 策略 {e.recommended_strategy}</div>
                {e.delay_minutes !== null && e.delay_minutes !== undefined && (
                  <div>延迟分钟 {e.delay_minutes}</div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
      <div className="mt-3">
        <h3 className="text-sm font-medium text-slate-700">最近建议反馈</h3>
        {recentFeedbacks.length === 0 ? (
          <div className="mt-2 text-sm text-slate-500">暂无建议反馈</div>
        ) : (
          <div className="mt-2 space-y-2 text-sm">
            {recentFeedbacks.map((f) => (
              <div key={f.feedback_id} className="rounded border border-slate-200 p-3">
                <div>动作 {f.action} / 路线 {f.route_id}</div>
                {f.reason && <div className="text-slate-600">原因：{f.reason}</div>}
                {f.strategy_hint && <div className="text-amber-700">提示：{f.strategy_hint}</div>}
                {f.suggest_replan && (
                  <button
                    type="button"
                    className="mt-2 rounded border border-amber-300 bg-amber-50 px-2 py-1 text-xs text-amber-900 disabled:cursor-not-allowed disabled:opacity-60"
                    onClick={() => onQuickReplanFromHint?.(f)}
                    disabled={isQuickReplanning}
                  >
                    {isQuickReplanning ? '重规划中...' : '按提示执行轻量重规划'}
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
