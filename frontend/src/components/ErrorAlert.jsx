import { AlertCircle, RotateCcw } from 'lucide-react'

export default function ErrorAlert({
  title = 'Error',
  message,
  details = [],
  onRetry,
  retryDisabled = false,
}) {
  if (!message) return null

  return (
    <div
      role="alert"
      className="rounded-xl border border-rose-200 bg-rose-50/90 p-4 text-rose-900"
    >
      <div className="flex items-start gap-3">
        <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
        <div className="flex-1 space-y-1.5">
          <h3 className="text-sm font-semibold text-rose-900">{title}</h3>
          <p className="text-sm text-rose-800">{message}</p>
          {details.length > 0 && (
            <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-rose-700">
              {details.map((item, idx) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
          )}
          {typeof onRetry === 'function' && (
            <div className="pt-1.5">
              <button
                type="button"
                disabled={retryDisabled}
                onClick={onRetry}
                className="inline-flex items-center gap-1.5 rounded-lg border border-rose-300 bg-white px-3 py-1.5 text-xs font-semibold text-rose-800 shadow-xs transition-colors hover:bg-rose-100 disabled:cursor-not-allowed disabled:opacity-50"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                Retry Analysis
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
