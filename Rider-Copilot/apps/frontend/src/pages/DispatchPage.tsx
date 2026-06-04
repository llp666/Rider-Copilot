import { useCallback, useEffect, useRef, useState } from 'react'
import { AgentSuggestionCard } from '../components/AgentSuggestionCard'
import { EventReportPanel } from '../components/EventReportPanel'
import { PageNav } from '../components/PageNav'
import { RouteSummaryPanel } from '../components/RouteSummaryPanel'
import { RouteTimeline } from '../components/RouteTimeline'
import { TaskPoolCard } from '../components/TaskPoolCard'
import { TimelineEventCard } from '../components/TimelineEventCard'
import { ToastStack } from '../components/ToastStack'
import { useRiderActions } from '../hooks/useRiderActions'
import { useRiderRealtime } from '../hooks/useRiderRealtime'
import { useRouteStore } from '../store/routeStore'
import type {
  EventUnderstanding,
  QuickReplanRequestedPayload,
  ReasoningCompletedPayload,
  ReasoningStartedPayload,
  ReasoningTokenPayload,
  ReasoningStepPayload,
  RecentEventSummary,
  RiderOrder,
  RiderRouteResponse,
  SuggestionFeedbackAction,
  SuggestionFeedbackResponse,
  TimelineEvent,
  ToastMessage,
  TriggerEvent,
} from '../types/rider'

interface ReasoningTraceRecord {
  traceId: string
  scenario: string
  routeId: string
  steps: string[]
  completed: boolean
}

export function DispatchPage() {
  const riderId = 'rider_001'
  const route = useRouteStore(s => s.route)
  const setRoute = useRouteStore(s => s.setRoute)
  const [orders, setOrders] = useState<RiderOrder[]>([])
  const [recentEvents, setRecentEvents] = useState<RecentEventSummary[]>([])
  const [recentFeedbacks, setRecentFeedbacks] = useState<SuggestionFeedbackResponse[]>([])
  const [eventType, setEventType] = useState('MERCHANT_DELAYED')
  const [message, setMessage] = useState('商家还要等12分钟')
  const [status, setStatus] = useState('准备就绪')
  const [compactMode, setCompactMode] = useState(true)
  const [toasts, setToasts] = useState<ToastMessage[]>([])
  const [isRefreshing, setIsRefreshing] = useState(false)
  const [isPlanning, setIsPlanning] = useState(false)
  const [isReporting, setIsReporting] = useState(false)
  const [isSubmittingFeedback, setIsSubmittingFeedback] = useState(false)
  const [isQuickReplanning, setIsQuickReplanning] = useState(false)
  const [eventUnderstanding, setEventUnderstanding] = useState<EventUnderstanding | null>(null)
  const [reasoningTraceId, setReasoningTraceId] = useState<string>('')
  const [reasoningScenario, setReasoningScenario] = useState<string>('')
  const [reasoningRouteId, setReasoningRouteId] = useState<string>('')
  const [reasoningLiveText, setReasoningLiveText] = useState<string>('')
  const [reasoningSteps, setReasoningSteps] = useState<string[]>([])
  const [reasoningHistory, setReasoningHistory] = useState<ReasoningTraceRecord[]>([])
  const [eventTimeline, setEventTimeline] = useState<TimelineEvent[]>([])
  const [expandedTimelineIds, setExpandedTimelineIds] = useState<Record<string, boolean>>({})
  const [livePanel, setLivePanel] = useState<'reasoning' | 'timeline'>('reasoning')
  const [insertOrderId, setInsertOrderId] = useState(`order_new_${Date.now().toString().slice(-4)}`)
  const {
    reloadTasks: reloadTasksAction,
    runInitialPlan: runInitialPlanAction,
    sendSuggestionFeedback: sendSuggestionFeedbackAction,
    quickReplan: quickReplanAction,
    reportAndReplan: reportAndReplanAction,
  } = useRiderActions(riderId)
  const toastLastShownRef = useRef<Record<string, number>>({})
  const reasoningStepSeenRef = useRef<Set<string>>(new Set())
  const timelineDedupeRef = useRef<Record<string, number>>({})

  const buildTimelineDedupeKey = useCallback((type: TimelineEvent['type'], payload: unknown): string => {
    const p = (payload ?? {}) as Record<string, unknown>
    const eventId = typeof p.event_id === 'string' ? p.event_id : ''
    const routeId = typeof p.route_id === 'string' ? p.route_id : ''
    const feedbackId = typeof p.feedback_id === 'string' ? p.feedback_id : ''
    const traceId = typeof p.trace_id === 'string' ? p.trace_id : ''
    const quickOrderId = typeof p.order_id === 'string' ? p.order_id : ''
    return `${type}|${eventId}|${routeId}|${feedbackId}|${traceId}|${quickOrderId}`
  }, [])

  const pushTimeline = useCallback((type: TimelineEvent['type'], payload: unknown) => {
    const dedupeKey = buildTimelineDedupeKey(type, payload)
    const now = Date.now()
    const last = timelineDedupeRef.current[dedupeKey] ?? 0
    if (now - last < 1500) {
      return
    }
    timelineDedupeRef.current[dedupeKey] = now

    setEventTimeline(prev => {
      const next = [
        {
          id: `${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
          at: new Date().toLocaleTimeString('zh-CN', { hour12: false }),
          type,
          payload,
        },
        ...prev,
      ]
      return next.slice(0, 12)
    })
  }, [buildTimelineDedupeKey])

  const pushToast = useCallback((level: ToastMessage['level'], text: string) => {
    const dedupeKey = `${level}:${text}`
    const now = Date.now()
    const lastShown = toastLastShownRef.current[dedupeKey] ?? 0
    if (now - lastShown < 1200) return
    toastLastShownRef.current[dedupeKey] = now

    const id = `${Date.now()}_${Math.random().toString(36).slice(2, 8)}`
    setToasts(prev => [{ id, level, text }, ...prev].slice(0, 4))
    window.setTimeout(() => {
      setToasts(prev => prev.filter(t => t.id !== id))
    }, 2800)
  }, [])

  const closeToast = useCallback((id: string) => {
    setToasts(prev => prev.filter(t => t.id !== id))
  }, [])

  const toggleTimeline = (id: string) => {
    setExpandedTimelineIds(prev => ({ ...prev, [id]: !prev[id] }))
  }

  const reloadTasks = useCallback(async () => {
    setIsRefreshing(true)
    try {
      const data = await reloadTasksAction()
      setOrders(data.orders)
      setRecentEvents(data.recent_events ?? [])
      setRecentFeedbacks(data.recent_feedbacks ?? [])
    } finally {
      setIsRefreshing(false)
    }
  }, [reloadTasksAction])

  const runInitialPlan = useCallback(async () => {
    setIsPlanning(true)
    try {
      const res = await runInitialPlanAction()
      setRoute(res)
      setStatus('已生成初始路线')
    } catch {
      setStatus('初始规划失败，请稍后重试')
      pushToast('error', '初始规划失败，请检查服务状态')
    } finally {
      setIsPlanning(false)
    }
  }, [pushToast, runInitialPlanAction])

  const reportAndReplan = useCallback(async () => {
    setIsReporting(true)
    try {
      const result = await reportAndReplanAction({
        eventType,
        message,
        insertOrderId,
        firstOrderId: orders[0]?.order_id,
      })
      if (result.tasksData) {
        setOrders(result.tasksData.orders)
        setRecentEvents(result.tasksData.recent_events ?? [])
        setRecentFeedbacks(result.tasksData.recent_feedbacks ?? [])
      }
      setEventUnderstanding(result.eventUnderstanding)
      if (result.route) {
        setRoute(result.route)
      }
      setStatus(result.status)
    } catch (error) {
      const msg = error instanceof Error ? error.message : 'UNKNOWN'
      if (msg.startsWith('INSERT_FAILED:')) {
        setStatus(`新订单插入失败：${msg.replace('INSERT_FAILED:', '')}`)
        pushToast('error', `新订单插入失败：${msg.replace('INSERT_FAILED:', '')}`)
        return
      }
      if (msg === 'NO_ACTIVE_ORDER') {
        setStatus('暂无可上报的活动订单')
        pushToast('warn', '暂无可上报的活动订单')
        return
      }
      setStatus('异常上报失败，请稍后重试')
      pushToast('error', '异常上报失败，请稍后重试')
    } finally {
      setIsReporting(false)
    }
  }, [eventType, insertOrderId, message, orders, pushToast, reportAndReplanAction])

  const submitSuggestionFeedback = useCallback(async (action: SuggestionFeedbackAction) => {
    if (!route?.route_id) {
      pushToast('warn', '尚无可反馈的路线建议')
      return
    }
    setIsSubmittingFeedback(true)
    try {
      const defaultReason =
        action === 'IGNORE'
          ? '骑手已选择忽略当前建议'
          : action === 'REPORT_ISSUE'
            ? '建议与当前路况不一致'
            : '骑手确认执行当前建议'
      const payload = await sendSuggestionFeedbackAction({
        routeId: route.route_id,
        action,
        reason: defaultReason,
      })
      pushTimeline('SUGGESTION_FEEDBACK', payload)
      const actionText =
        action === 'ACKNOWLEDGE' ? '已确认建议' : action === 'IGNORE' ? '已忽略建议' : '已提交建议问题'
      setStatus(payload.strategy_hint ? `${actionText}（建议复核路线）` : actionText)
      pushToast('success', actionText)
      if (payload.strategy_hint) {
        pushToast('warn', payload.strategy_hint)
      }
      reloadTasks()
    } catch {
      pushToast('error', '建议反馈提交失败')
    } finally {
      setIsSubmittingFeedback(false)
    }
  }, [pushTimeline, pushToast, reloadTasks, route?.route_id, sendSuggestionFeedbackAction])

  const quickReplanFromHint = useCallback(async (feedback: SuggestionFeedbackResponse) => {
    if (!orders[0]?.order_id) {
      pushToast('warn', '暂无可重规划的活动订单')
      return
    }
    setIsQuickReplanning(true)
    try {
      const result = await quickReplanAction({
        orderId: orders[0].order_id,
        reason: feedback.strategy_hint || '根据建议反馈触发轻量重规划',
      })
      setRoute(result.route)
      setStatus('已按提示完成轻量重规划')
      pushToast('success', '已按提示执行轻量重规划')
      await reloadTasks()
    } catch {
      pushToast('error', '轻量重规划失败，请稍后重试')
    } finally {
      setIsQuickReplanning(false)
    }
  }, [orders, pushToast, quickReplanAction, reloadTasks, setRoute])

  useEffect(() => {
    reloadTasks()
  }, [reloadTasks])

  const handleEventReported = useCallback((payload: unknown) => {
    pushTimeline('EVENT_REPORTED', payload ?? {})
  }, [pushTimeline])

  const handleReplanTriggered = useCallback((payload: unknown) => {
    const evt = (payload ?? {}) as TriggerEvent
    pushTimeline('REPLAN_TRIGGERED', evt)
    setEventUnderstanding({
      severity: evt.severity ?? 'medium',
      recommended_strategy: evt.recommended_strategy ?? 'LOCAL_REPAIR',
      delay_minutes: evt.delay_minutes ?? null,
      evidence: evt.understanding_evidence ?? [],
      need_sop: false,
      sop_context: '',
    })
    setStatus('已收到重规划触发原因')
    pushToast('success', '收到重规划触发事件')
  }, [pushTimeline, pushToast])

  const handleRouteUpdated = useCallback((payload: unknown) => {
    const nextRoute = payload as RiderRouteResponse
    pushTimeline('ROUTE_UPDATED', nextRoute ?? {})
    setRoute(nextRoute)
    setStatus('已收到实时路线更新')
  }, [pushTimeline])

  const handleSuggestionFeedback = useCallback((payload: unknown) => {
    const feedback = payload as SuggestionFeedbackResponse
    pushTimeline('SUGGESTION_FEEDBACK', feedback)
  }, [pushTimeline])

  const handleQuickReplanRequested = useCallback((payload: unknown) => {
    const quick = payload as QuickReplanRequestedPayload
    pushTimeline('QUICK_REPLAN_REQUESTED', quick)
  }, [pushTimeline])

  const handleReasoningStarted = useCallback((payload: unknown) => {
    const body = payload as ReasoningStartedPayload
    setReasoningTraceId(body.trace_id)
    setReasoningScenario(body.scenario)
    setReasoningRouteId(body.route_id)
    setReasoningSteps([])
    setReasoningLiveText('')
    reasoningStepSeenRef.current = new Set()
    setReasoningHistory(prev => {
      const filtered = prev.filter(t => t.traceId !== body.trace_id)
      const next: ReasoningTraceRecord = {
        traceId: body.trace_id,
        scenario: body.scenario,
        routeId: body.route_id,
        steps: [],
        completed: false,
      }
      return [next, ...filtered].slice(0, 8)
    })
  }, [])

  const handleReasoningToken = useCallback((payload: unknown) => {
    const body = payload as ReasoningTokenPayload
    setReasoningTraceId(body.trace_id)
    setReasoningRouteId(body.route_id)
    setReasoningLiveText(prev => `${prev}${body.chunk}`.slice(-180))
  }, [])

  const handleReasoningStep = useCallback((payload: unknown) => {
    const body = payload as ReasoningStepPayload
    const dedupeKey = `${body.trace_id}:${body.index}:${body.text}`
    if (reasoningStepSeenRef.current.has(dedupeKey)) {
      return
    }
    reasoningStepSeenRef.current.add(dedupeKey)
    setReasoningTraceId(body.trace_id)
    setReasoningRouteId(body.route_id)
    setReasoningSteps(prev => [...prev, `${body.index}. ${body.text}`].slice(-8))
    setReasoningLiveText('')
    setReasoningHistory(prev =>
      prev.map(t =>
        t.traceId === body.trace_id
          ? { ...t, steps: [...t.steps, `${body.index}. ${body.text}`].slice(-12) }
          : t,
      ),
    )
  }, [])

  const handleReasoningCompleted = useCallback((payload: unknown) => {
    const body = payload as ReasoningCompletedPayload
    setReasoningTraceId(body.trace_id)
    setReasoningRouteId(body.route_id)
    setReasoningHistory(prev =>
      prev.map(t => (t.traceId === body.trace_id ? { ...t, completed: true } : t)),
    )
    pushToast('success', `推理完成，共 ${body.steps} 步`)
  }, [pushToast])

  useRiderRealtime({
    riderId,
    onEventReported: handleEventReported,
    onReplanTriggered: handleReplanTriggered,
    onRouteUpdated: handleRouteUpdated,
    onSuggestionFeedback: handleSuggestionFeedback,
    onQuickReplanRequested: handleQuickReplanRequested,
    onReasoningStarted: handleReasoningStarted,
    onReasoningToken: handleReasoningToken,
    onReasoningStep: handleReasoningStep,
    onReasoningCompleted: handleReasoningCompleted,
  })

  return (
    <div className="min-h-screen bg-slate-50">
      <ToastStack toasts={toasts} onClose={closeToast} />
      <main className="mx-auto max-w-4xl px-4 py-8 space-y-6">
        <div className="rounded-2xl bg-white p-5 shadow-sm">
          <PageNav current="#dispatch" />
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h1 className="text-xl font-semibold text-slate-800">Rider Copilot 本地调度台</h1>
            <button
              type="button"
              className="rounded border border-slate-300 bg-white px-2 py-1 text-xs text-slate-700"
              onClick={() => setCompactMode(v => !v)}
            >
              {compactMode ? '切换完整模式' : '切换精简模式'}
            </button>
          </div>
          <p className="mt-2 text-sm text-slate-600">骑手：{riderId} ｜ 状态：{status}</p>
          <div className="mt-4 flex flex-wrap gap-2">
            <button
              className="rounded bg-indigo-600 px-3 py-2 text-white disabled:cursor-not-allowed disabled:opacity-60"
              onClick={reloadTasks}
              disabled={isRefreshing || isPlanning || isReporting}
            >
              {isRefreshing ? '刷新中...' : '刷新任务池'}
            </button>
            <button
              className="rounded bg-emerald-600 px-3 py-2 text-white disabled:cursor-not-allowed disabled:opacity-60"
              onClick={runInitialPlan}
              disabled={isRefreshing || isPlanning || isReporting}
            >
              {isPlanning ? '规划中...' : '生成初始规划'}
            </button>
          </div>
        </div>

        <TaskPoolCard
          orders={orders}
          recentEvents={recentEvents}
          recentFeedbacks={recentFeedbacks}
          onQuickReplanFromHint={quickReplanFromHint}
          isQuickReplanning={isQuickReplanning}
        />
        <AgentSuggestionCard
          route={route}
          onFeedback={submitSuggestionFeedback}
          isSubmittingFeedback={isSubmittingFeedback}
        />
        {!compactMode && <RouteTimeline route={route} />}
        {compactMode && (
          <details className="rounded-2xl bg-white p-5 shadow-sm">
            <summary className="cursor-pointer text-sm font-medium text-slate-800">展开配送时间轴</summary>
            <div className="mt-3">
              <RouteTimeline route={route} />
            </div>
          </details>
        )}
        <EventReportPanel
          eventType={eventType}
          message={message}
          insertOrderId={insertOrderId}
          eventUnderstanding={eventUnderstanding}
          onEventTypeChange={setEventType}
          onMessageChange={setMessage}
          onInsertOrderIdChange={setInsertOrderId}
          onSubmit={reportAndReplan}
          isSubmitting={isReporting}
        />
        {!compactMode && <RouteSummaryPanel route={route} />}
        {compactMode && (
          <details className="rounded-2xl bg-white p-5 shadow-sm">
            <summary className="cursor-pointer text-sm font-medium text-slate-800">展开路线详情</summary>
            <div className="mt-3">
              <RouteSummaryPanel route={route} />
            </div>
          </details>
        )}

        <section className="rounded-2xl bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between gap-3">
            <h2 className="font-medium text-slate-800">实时分析面板</h2>
            <div className="flex items-center gap-2 rounded border border-slate-200 p-1 text-xs">
              <button
                type="button"
                className={`rounded px-2 py-1 ${livePanel === 'reasoning' ? 'bg-indigo-600 text-white' : 'text-slate-700'}`}
                onClick={() => setLivePanel('reasoning')}
              >
                推理流
              </button>
              <button
                type="button"
                className={`rounded px-2 py-1 ${livePanel === 'timeline' ? 'bg-indigo-600 text-white' : 'text-slate-700'}`}
                onClick={() => setLivePanel('timeline')}
              >
                事件流
              </button>
            </div>
          </div>
          {livePanel === 'reasoning' && (
            <>
              {reasoningSteps.length === 0 ? (
                <div className="mt-3 text-sm text-slate-500">等待下一次规划/重规划触发推理流…</div>
              ) : (
                <div className="mt-3 space-y-2 text-sm">
                  <div className="rounded border border-slate-200 bg-slate-50 p-2 text-xs text-slate-600">
                    Trace: {reasoningTraceId || '-'} / 场景: {reasoningScenario || '-'} / 路线: {reasoningRouteId || '-'}
                  </div>
                  {reasoningLiveText && (
                    <div className="rounded border border-emerald-100 bg-emerald-50/60 p-2 text-slate-700">
                      实时生成：{reasoningLiveText}
                    </div>
                  )}
                  {reasoningSteps.map((line, idx) => (
                    <div key={`${reasoningTraceId}_${idx}`} className="rounded border border-indigo-100 bg-indigo-50/40 p-2 text-slate-700">
                      {line}
                    </div>
                  ))}
                  {reasoningHistory.length > 0 && (
                    <div className="rounded border border-slate-200 bg-white p-2">
                      <div className="mb-2 text-xs font-medium text-slate-700">推理回放</div>
                      <div className="flex flex-wrap gap-2">
                        {reasoningHistory.map((trace) => (
                          <button
                            key={trace.traceId}
                            type="button"
                            className="rounded border border-slate-300 px-2 py-1 text-xs text-slate-700"
                            onClick={() => {
                              setReasoningTraceId(trace.traceId)
                              setReasoningScenario(trace.scenario)
                              setReasoningRouteId(trace.routeId)
                              setReasoningSteps(trace.steps)
                            }}
                          >
                            {trace.scenario} / {trace.routeId || '-'} {trace.completed ? '✓' : '...'}
                          </button>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </>
          )}
          {livePanel === 'timeline' && (
            <>
              {eventTimeline.length === 0 ? (
                <div className="mt-3 text-sm text-slate-500">暂无实时事件，先进行一次异常上报与重规划。</div>
              ) : (
                <div className="mt-3 space-y-2 text-sm">
                  {eventTimeline.map((item) => (
                    <TimelineEventCard
                      key={item.id}
                      item={item}
                      expanded={!!expandedTimelineIds[item.id]}
                      onToggle={toggleTimeline}
                    />
                  ))}
                </div>
              )}
            </>
          )}
        </section>
      </main>
    </div>
  )
}
