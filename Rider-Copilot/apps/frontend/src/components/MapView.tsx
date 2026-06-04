import { useEffect, useRef } from 'react'
import { loadAmapScript } from '../services/amapLoader'
import type { RiderRouteResponse } from '../types/rider'

interface Props {
  route: RiderRouteResponse | null
  selectedStepOrder: number | null
  onSelectStep: (stepOrder: number) => void
}

type GeoStep = NonNullable<RiderRouteResponse['steps'][number]> & {
  longitude: number
  latitude: number
}

export function MapView({ route, selectedStepOrder, onSelectStep }: Props) {
  const steps = route?.steps ?? []
  const onSelectRef = useRef(onSelectStep)
  onSelectRef.current = onSelectStep

  const amapKey = (import.meta.env.VITE_AMAP_KEY ?? '').trim()
  const containerRef = useRef<HTMLDivElement>(null)
  const mapRef = useRef<InstanceType<NonNullable<Window['AMap']>['Map']> | null>(null)

  const geoSteps: GeoStep[] = steps.filter(
    (s): s is GeoStep =>
      typeof s.longitude === 'number' &&
      typeof s.latitude === 'number' &&
      !Number.isNaN(s.longitude) &&
      !Number.isNaN(s.latitude),
  )

  const pathKey = geoSteps.map((s) => `${s.step_order}:${s.longitude},${s.latitude}`).join('|')
  const useRealMap = Boolean(amapKey && geoSteps.length > 0)

  useEffect(() => {
    return () => {
      mapRef.current?.destroy()
      mapRef.current = null
    }
  }, [])

  useEffect(() => {
    if (!useRealMap) {
      mapRef.current?.destroy()
      mapRef.current = null
      return
    }

    const el = containerRef.current
    if (!el) return

    let cancelled = false

    void (async () => {
      try {
        await loadAmapScript(amapKey)
      } catch {
        return
      }
      if (cancelled || !window.AMap) return

      const AMap = window.AMap
      if (!mapRef.current) {
        mapRef.current = new AMap.Map(el, { viewMode: '2D', zoom: 12 })
      }
      const map = mapRef.current
      map.clearMap()

      const path = geoSteps.map((s) => [s.longitude, s.latitude])
      const polyline = new AMap.Polyline({
        path,
        strokeColor: '#94a3b8',
        strokeWeight: 5,
        strokeOpacity: 0.95,
        lineJoin: 'round',
      })
      map.add(polyline)

      for (const step of geoSteps) {
        const active = selectedStepOrder === step.step_order
        const marker = new AMap.Marker({
          position: [step.longitude, step.latitude],
          title: `${step.step_order}. ${step.location_name}`,
          label: {
            content: `<span style="
              display:inline-flex;align-items:center;justify-content:center;
              min-width:22px;height:22px;padding:0 6px;border-radius:9999px;
              font-size:11px;font-weight:700;color:#fff;
              background:${active ? '#4f46e5' : '#64748b'};
              border:2px solid #fff;box-shadow:0 1px 3px rgba(0,0,0,0.2);
            ">${step.step_order}</span>`,
            direction: 'top',
          },
        })
        marker.on('click', () => onSelectRef.current(step.step_order))
        map.add(marker)
      }

      map.setFitView(undefined, false, [48, 48, 48, 48], 16)
    })()

    return () => {
      cancelled = true
    }
  }, [useRealMap, amapKey, pathKey, selectedStepOrder])

  const svgWidth = 760
  const svgHeight = 240
  const points = steps.map((s, idx) => {
    const slot = idx + 1
    const x = Math.round((slot * svgWidth) / (steps.length + 1))
    const wave = idx % 2 === 0 ? 28 : -28
    const y = Math.round(svgHeight / 2 + wave)
    return { step: s, x, y }
  })
  const polyline = points.map(p => `${p.x},${p.y}`).join(' ')

  if (steps.length === 0) {
    return (
      <div className="rounded-2xl bg-white p-5 shadow-sm">
        <h2 className="font-medium text-slate-800">地图视图</h2>
        <div className="mt-3 text-sm text-slate-500">暂无路线点位，先生成路线。</div>
      </div>
    )
  }

  const title = useRealMap ? '地图视图（高德）' : '地图视图（轻量示意）'

  return (
    <div className="rounded-2xl bg-white p-5 shadow-sm">
      <h2 className="font-medium text-slate-800">{title}</h2>
      {!amapKey && (
        <p className="mt-1 text-xs text-slate-500">
          在环境变量中设置 <code className="rounded bg-slate-100 px-1">VITE_AMAP_KEY</code> 可启用高德地图（见{' '}
          <code className="rounded bg-slate-100 px-1">.env.sample</code>）。
        </p>
      )}
      {amapKey && geoSteps.length === 0 && (
        <p className="mt-1 text-xs text-amber-700">
          当前路线步骤缺少经纬度，已回退为下方 SVG 示意；请确认编排器已返回 longitude / latitude。
        </p>
      )}
      <div className="mt-3 rounded-xl border border-slate-200 bg-slate-50 p-4">
        {useRealMap && (
          <div
            ref={containerRef}
            className="h-[min(360px,55vh)] w-full min-h-[240px] rounded-lg border border-slate-200 bg-slate-100"
          />
        )}
        {(!useRealMap || geoSteps.length === 0) && (
          <div className="overflow-x-auto rounded border border-slate-200 bg-white p-2">
            <svg width={svgWidth} height={svgHeight} viewBox={`0 0 ${svgWidth} ${svgHeight}`}>
              <rect x="0" y="0" width={svgWidth} height={svgHeight} fill="#f8fafc" />
              <polyline
                fill="none"
                stroke="#94a3b8"
                strokeWidth="3"
                strokeLinecap="round"
                strokeLinejoin="round"
                points={polyline}
              />
              {points.map((p) => {
                const active = selectedStepOrder === p.step.step_order
                return (
                  <g
                    key={`${p.step.step_order}-${p.step.order_id}`}
                    onClick={() => onSelectStep(p.step.step_order)}
                    style={{ cursor: 'pointer' }}
                  >
                    <circle
                      cx={p.x}
                      cy={p.y}
                      r={active ? 11 : 9}
                      fill={active ? '#4f46e5' : '#64748b'}
                    />
                    <text
                      x={p.x}
                      y={p.y + 4}
                      textAnchor="middle"
                      fontSize="10"
                      fill="#ffffff"
                      fontWeight="700"
                    >
                      {p.step.step_order}
                    </text>
                    <text
                      x={p.x}
                      y={p.y + 24}
                      textAnchor="middle"
                      fontSize="10"
                      fill="#334155"
                    >
                      {p.step.location_name}
                    </text>
                  </g>
                )
              })}
            </svg>
          </div>
        )}
        <div className="space-y-2">
          {steps.map((s, idx) => {
            const active = selectedStepOrder === s.step_order
            return (
              <div key={`${s.step_order}-${s.order_id}`} className="flex items-start gap-3">
                <button
                  type="button"
                  onClick={() => onSelectStep(s.step_order)}
                  className={`mt-0.5 h-6 w-6 rounded-full text-xs text-white ${
                    active ? 'bg-indigo-600' : 'bg-slate-400'
                  }`}
                >
                  {s.step_order}
                </button>
                <div
                  className={`flex-1 rounded border p-2 text-sm ${
                    active ? 'border-indigo-300 bg-indigo-50' : 'border-slate-200 bg-white'
                  }`}
                >
                  <div>
                    {s.action} {s.order_id} @ {s.location_name}
                  </div>
                  <div className="text-slate-500">
                    ETA {s.eta_minutes} 分钟 / 风险 {s.risk_level}
                  </div>
                </div>
                {idx < steps.length - 1 && <div className="ml-3 mt-8 h-5 w-px bg-slate-300" />}
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
