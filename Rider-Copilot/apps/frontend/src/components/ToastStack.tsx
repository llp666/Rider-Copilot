import { Toast } from './Toast'
import type { ToastMessage } from '../types/rider'

interface Props {
  toasts: ToastMessage[]
  onClose?: (id: string) => void
}

export function ToastStack({ toasts, onClose }: Props) {
  if (toasts.length === 0) return null
  return (
    <div className="fixed right-4 top-4 z-50 space-y-2">
      {toasts.map((toast) => (
        <Toast key={toast.id} toast={toast} onClose={onClose} />
      ))}
    </div>
  )
}
