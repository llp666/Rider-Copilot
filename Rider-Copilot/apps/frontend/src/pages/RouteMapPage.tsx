import { useCallback, useEffect, useRef, useState } from 'react'
import { MapView } from '../components/MapView'
import { PageNav } from '../components/PageNav'
import { RouteSummaryPanel } from '../components/RouteSummaryPanel'
import { ToastStack } from '../components/ToastStack'
import { useRiderActions } from '../hooks/useRiderActions'
import { useRiderRealtime } from '../hooks/useRiderRealtime'
import { useRouteStore } from '../store/routeStore'
import type { RiderRouteResponse, ToastMessage } from '../types/rider'

export function RouteMapPage() {
  const riderId = 'rider_001'
  const route = useRouteStore(s => s.route)
  const setRoute = useRouteStore(s => s.setRoute)
  const [status, setStatus] = useState('准备就绪')
  const [isPlanning, setIsPlanning] = useState(false)
  const [selectedStepOrder, setSelectedStepOrder] = useState<number | null>(null)
  const [toasts, setToasts] = useState<ToastMessage[]>([])
  const toastLastShownRef = useRef<Record<string, number>>({})
  const { runInitialPlan } = useRiderActions(riderId)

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

  const loadRoute = useCallback(async () => {
    setIsPlanning(true)
    try {
      const res = await runInitialPlan()
      setRoute(res)
      setSelectedStepOrder(res.steps[0]?.step_order ?? null)
      setStatus('已生成初始路线')
      pushToast('success', '路线加载成功')
    } catch {
      setStatus('路线加载失败')
      pushToast('error', '路线加载失败，请检查服务状态')
    } finally {
      setIsPlanning(false)
    }
  }, [pushToast, runInitialPlan, setRoute])

  useEffect(() => {
    if (route?.steps?.length) {
      setSelectedStepOrder(prev => prev ?? route.steps[0]?.step_order ?? null)
      setStatus('已加载共享路线')
      return
    }
    loadRoute()
  }, [loadRoute, route])

  const handleReplanToast = useCallback(() => {
    pushToast('warn', '收到重规划触发，等待路线更新…')
  }, [pushToast])

  const handleRouteUpdated = useCallback(
    (payload: unknown) => {
      const nextRoute = payload as RiderRouteResponse
      setRoute(nextRoute)
      setSelectedStepOrder(nextRoute.steps[0]?.step_order ?? null)
      setStatus('已收到实时路线更新')
      pushToast('success', '地图路线已刷新')
    },
    [pushToast, setRoute],
  )

  const noopEvent = useCallback(() => {}, [])

  useRiderRealtime({
    riderId,
    onEventReported: noopEvent,
    onReplanTriggered: handleReplanToast,
    onRouteUpdated: handleRouteUpdated,
  })

  return (
    <div className="min-h-screen bg-slate-50">
      <ToastStack toasts={toasts} onClose={closeToast} />
      <main className="mx-auto max-w-4xl px-4 py-8 space-y-6">
        <div className="rounded-2xl bg-white p-5 shadow-sm">
          <PageNav current="#map" />
          <h1 className="text-xl font-semibold text-slate-800">Route Map Page</h1>
          <p className="mt-2 text-sm text-slate-600">骑手：{riderId} ｜ 状态：{status}</p>
          <button
            className="mt-3 rounded bg-emerald-600 px-3 py-2 text-white disabled:cursor-not-allowed disabled:opacity-60"
            onClick={loadRoute}
            disabled={isPlanning}
          >
            {isPlanning ? '加载中...' : '刷新路线'}
          </button>
        </div>
        <MapView route={route} selectedStepOrder={selectedStepOrder} onSelectStep={setSelectedStepOrder} />
        <RouteSummaryPanel
          route={route}
          selectedStepOrder={selectedStepOrder}
          onSelectStep={setSelectedStepOrder}
        />
      </main>
    </div>
  )
}
