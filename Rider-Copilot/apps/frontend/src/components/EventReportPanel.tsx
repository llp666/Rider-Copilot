import type { EventUnderstanding } from '../types/rider'

interface Props {
  eventType: string
  message: string
  insertOrderId: string
  eventUnderstanding: EventUnderstanding | null
  onEventTypeChange: (value: string) => void
  onMessageChange: (value: string) => void
  onInsertOrderIdChange: (value: string) => void
  onSubmit: () => void
  isSubmitting?: boolean
}

export function EventReportPanel({
  eventType,
  message,
  insertOrderId,
  eventUnderstanding,
  onEventTypeChange,
  onMessageChange,
  onInsertOrderIdChange,
  onSubmit,
  isSubmitting = false,
}: Props) {
  return (
    <div className="rounded-2xl bg-white p-5 shadow-sm">
      <h2 className="font-medium text-slate-800">异常上报与重规划</h2>
      <div className="mt-3 flex flex-wrap gap-3">
        <select
          className="rounded border border-slate-300 px-2 py-1"
          value={eventType}
          disabled={isSubmitting}
          onChange={e => onEventTypeChange(e.target.value)}
        >
          <option value="MERCHANT_DELAYED">商家延迟</option>
          <option value="USER_ADDRESS_CHANGED">用户改地址</option>
          <option value="ROUTE_DEVIATED">骑手偏航</option>
          <option value="USER_UNREACHABLE">用户联系不上</option>
          <option value="NEW_ORDER_INSERTED">新订单插入</option>
          <option value="VEHICLE_ISSUE">车辆异常（没电/故障）</option>
          <option value="CUSTOM">自定义异常</option>
        </select>
        {eventType === 'NEW_ORDER_INSERTED' && (
          <input
            className="rounded border border-slate-300 px-2 py-1"
            value={insertOrderId}
            disabled={isSubmitting}
            onChange={e => onInsertOrderIdChange(e.target.value)}
            placeholder="新订单ID"
          />
        )}
        <input
          className="min-w-[280px] flex-1 rounded border border-slate-300 px-2 py-1"
          value={message}
          disabled={isSubmitting}
          onChange={e => onMessageChange(e.target.value)}
          placeholder={eventType === 'CUSTOM' ? '请输入自定义异常描述，例如：商家说还要等8分钟' : ''}
        />
        <button
          className="rounded bg-amber-600 px-3 py-2 text-white disabled:cursor-not-allowed disabled:opacity-60"
          onClick={onSubmit}
          disabled={isSubmitting}
        >
          {isSubmitting ? '处理中...' : '上报并重规划'}
        </button>
      </div>
      {eventUnderstanding && (
        <div className="mt-3 rounded border border-slate-200 bg-slate-50 p-3 text-sm">
          {eventUnderstanding.resolved_event_type && (
            <div>
              识别事件类型：{eventUnderstanding.resolved_event_type}
              {eventUnderstanding.recognized_from_custom && (
                <span className="text-slate-500">
                  {' '}(来自自定义，置信度 {eventUnderstanding.recognition_confidence ?? 0})
                </span>
              )}
            </div>
          )}
          <div>解析严重度：{eventUnderstanding.severity}</div>
          <div>推荐策略：{eventUnderstanding.recommended_strategy}</div>
          {eventUnderstanding.delay_minutes !== null && (
            <div>识别延迟分钟：{eventUnderstanding.delay_minutes}</div>
          )}
          <div>证据：{eventUnderstanding.evidence.join(' / ') || '无'}</div>
          {!!eventUnderstanding.candidate_scores?.length && (
            <div className="text-slate-600">
              候选判断：
              {eventUnderstanding.candidate_scores
                .map(x => `${x.event_type}(${x.score})`)
                .join(' / ')}
            </div>
          )}
          {eventUnderstanding.need_sop && (
            <div className="mt-1 text-slate-600">SOP：{eventUnderstanding.sop_context}</div>
          )}
        </div>
      )}
    </div>
  )
}
