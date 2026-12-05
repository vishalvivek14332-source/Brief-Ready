import { AlertCircle } from 'lucide-react'

export default function ErrorAlert({ title = 'Error', message, details = [] }) {
  if (!message) return null

  return (
    <div
      role="alert"
      className="rounded-xl border border-rose-200 bg-rose-50/90 p-4 text-rose-900"
    >
      <div className="flex items-start gap-3">
        <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
        <div className="space-y-1.5">
          <h3 className="text-sm font-semibold text-rose-900">{title}</h3>
          <p className="text-sm text-rose-800">{message}</p>
          {details.length > 0 && (
            <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-rose-700">
              {details.map((item, idx) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  )
}
