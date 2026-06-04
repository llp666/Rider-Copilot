import type { ToastMessage } from '../types/rider'

interface Props {
  toast: ToastMessage
  onClose?: (id: string) => void
}

const toneClass: Record<ToastMessage['level'], string> = {
  success: 'border-emerald-200 bg-emerald-50 text-emerald-700',
  warn: 'border-amber-200 bg-amber-50 text-amber-700',
  error: 'border-rose-200 bg-rose-50 text-rose-700',
}

export function Toast({ toast, onClose }: Props) {
  return (
    <div className={`min-w-[240px] rounded border px-3 py-2 text-sm shadow-sm ${toneClass[toast.level]}`}>
      <div className="flex items-start justify-between gap-3">
        <div>{toast.text}</div>
        {onClose && (
          <button
            type="button"
            className="rounded px-1 text-xs opacity-70 hover:opacity-100"
            onClick={() => onClose(toast.id)}
          >
            x
          </button>
        )}
      </div>
    </div>
  )
}
