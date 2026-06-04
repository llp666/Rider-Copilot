import { useCallback, useEffect, useRef, useState } from 'react'
import { EventReportPanel } from '../components/EventReportPanel'
import { PageNav } from '../components/PageNav'
import { ToastStack } from '../components/ToastStack'
import { useRiderActions } from '../hooks/useRiderActions'
import type { EventUnderstanding, RiderOrder, ToastMessage } from '../types/rider'

export function EventReportPage() {
  const riderId = 'rider_001'
  const [orders, setOrders] = useState<RiderOrder[]>([])
  const [eventType, setEventType] = useState('MERCHANT_DELAYED')
  const [message, setMessage] = useState('商家还要等12分钟')
  const [status, setStatus] = useState('准备就绪')
  const [eventUnderstanding, setEventUnderstanding] = useState<EventUnderstanding | null>(null)
  const [isReporting, setIsReporting] = useState(false)
  const [insertOrderId, setInsertOrderId] = useState(`order_new_${Date.now().toString().slice(-4)}`)
  const [toasts, setToasts] = useState<ToastMessage[]>([])
  const toastLastShownRef = useRef<Record<string, number>>({})
  const { reloadTasks, reportAndReplan } = useRiderActions(riderId)

  const pushToast = useCallback((level: ToastMessage['level'], text: string) => {
    const key = `${level}:${text}`
    const now = Date.now()
    if (now - (toastLastShownRef.current[key] ?? 0) < 1200) return
    toastLastShownRef.current[key] = now
    const id = `${Date.now()}_${Math.random().toString(36).slice(2, 8)}`
    setToasts(prev => [{ id, level, text }, ...prev].slice(0, 4))
    window.setTimeout(() => setToasts(prev => prev.filter(t => t.id !== id)), 2800)
  }, [])

  const closeToast = useCallback((id: string) => {
    setToasts(prev => prev.filter(t => t.id !== id))
  }, [])

  useEffect(() => {
    reloadTasks().then(data => setOrders(data.orders))
  }, [reloadTasks])

  const submit = useCallback(async () => {
    setIsReporting(true)
    try {
      const result = await reportAndReplan({
        eventType,
        message,
        insertOrderId,
        firstOrderId: orders[0]?.order_id,
      })
      setEventUnderstanding(result.eventUnderstanding)
      setStatus(result.status)
      pushToast('success', '异常上报成功')
    } catch (error) {
      const msg = error instanceof Error ? error.message : 'UNKNOWN'
      setStatus('异常上报失败，请稍后重试')
      pushToast('error', msg.startsWith('INSERT_FAILED:') ? `新订单插入失败：${msg.replace('INSERT_FAILED:', '')}` : '异常上报失败，请稍后重试')
    } finally {
      setIsReporting(false)
    }
  }, [eventType, insertOrderId, message, orders, pushToast, reportAndReplan])

  return (
    <div className="min-h-screen bg-slate-50">
      <ToastStack toasts={toasts} onClose={closeToast} />
      <main className="mx-auto max-w-4xl px-4 py-8 space-y-6">
        <div className="rounded-2xl bg-white p-5 shadow-sm">
          <PageNav current="#event" />
          <h1 className="text-xl font-semibold text-slate-800">Event Report Page</h1>
          <p className="mt-2 text-sm text-slate-600">骑手：{riderId} ｜ 状态：{status}</p>
        </div>
        <EventReportPanel
          eventType={eventType}
          message={message}
          insertOrderId={insertOrderId}
          eventUnderstanding={eventUnderstanding}
          onEventTypeChange={setEventType}
          onMessageChange={setMessage}
          onInsertOrderIdChange={setInsertOrderId}
          onSubmit={submit}
          isSubmitting={isReporting}
        />
      </main>
    </div>
  )
}
