import { Badge } from './Badge'

const TONE_MAP = {
  blue: 'bg-blue-50 text-blue-600 border-blue-100',
  violet: 'bg-violet-50 text-violet-600 border-violet-100',
  teal: 'bg-teal-50 text-teal-600 border-teal-100',
  amber: 'bg-amber-50 text-amber-600 border-amber-100',
  slate: 'bg-slate-100 text-slate-600 border-slate-200',
}

export function MetricCard({
  label,
  value = '—',
  helper,
  badge,
  badgeVariant = 'neutral',
  icon: Icon,
  tone = 'blue',
}) {
  return (
    <div className="nx-card nx-card-interactive p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-xs font-medium text-slate-500">{label}</p>
          <p className="mt-2 font-display text-2xl font-bold tracking-tight text-[#0F172A]">
            {value}
          </p>
        </div>
        {Icon && (
          <div
            className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border ${TONE_MAP[tone] || TONE_MAP.slate}`}
          >
            <Icon className="h-4.5 w-4.5" strokeWidth={1.85} />
          </div>
        )}
      </div>
      {(helper || badge) && (
        <div className="mt-3 flex items-center justify-between gap-2">
          {helper && <span className="text-xs text-slate-500 truncate">{helper}</span>}
          {badge && <Badge variant={badgeVariant}>{badge}</Badge>}
        </div>
      )}
    </div>
  )
}
