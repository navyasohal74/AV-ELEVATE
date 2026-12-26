import { Layers } from 'lucide-react'
import { Badge } from './Badge'

export function PhaseBanner({ phaseLabel, title, description }) {
  return (
    <div className="flex flex-col gap-2 rounded-xl border border-slate-200 bg-[#FBFAF6] px-4 py-3 sm:flex-row sm:items-center sm:justify-between shadow-[0_1px_2px_rgba(15,23,42,0.03)]">
      <div className="flex items-start gap-3">
        <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-slate-100 text-slate-600">
          <Layers className="h-3.5 w-3.5" />
        </div>
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-semibold text-[#292A27]">{title}</span>
            <Badge variant="violet">{phaseLabel}</Badge>
          </div>
          <p className="mt-0.5 text-xs text-slate-500 leading-relaxed">{description}</p>
        </div>
      </div>
    </div>
  )
}
