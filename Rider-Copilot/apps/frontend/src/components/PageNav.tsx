interface Props {
  current: '#dispatch' | '#event' | '#map'
}

export function PageNav({ current }: Props) {
  const base = 'rounded px-3 py-1 text-sm'
  const active = 'bg-slate-800 text-white'
  const idle = 'bg-slate-100 text-slate-700'
  return (
    <div className="mb-3 flex flex-wrap gap-2">
      <a href="#dispatch" className={`${base} ${current === '#dispatch' ? active : idle}`}>调度主页面</a>
      <a href="#event" className={`${base} ${current === '#event' ? active : idle}`}>异常上报页</a>
      <a href="#map" className={`${base} ${current === '#map' ? active : idle}`}>路线地图页</a>
    </div>
  )
}
