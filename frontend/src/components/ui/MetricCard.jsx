import { Badge } from './Badge'

const TONE_MAP = {
  blue: 'bg-[#F4ECE3] text-[#805B3D] border-[#DECAB5]',
  saddle: 'bg-[#F4ECE3] text-[#805B3D] border-[#DECAB5]',
  violet: 'bg-[#F4ECE3] text-[#805B3D] border-[#DECAB5]',
  teal: 'bg-[#EBF1ED] text-[#2F523E] border-[#C5D6CB]',
  amber: 'bg-[#F4ECE3] text-[#805B3D] border-[#DECAB5]',
  slate: 'bg-[#F0EEE7] text-[#5F5E58] border-[#D8D3C8]',
}

export function MetricCard({
  label,
  value = '—',
  helper,
  badge,
  badgeVariant = 'neutral',
  icon: Icon,
  tone = 'slate',
}) {
  return (
    <div className="nx-card nx-card-interactive p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-[11px] font-medium uppercase tracking-[0.06em] text-[#77766F]">
            {label}
          </p>
          <p className="mt-2 font-mono text-[26px] font-semibold leading-none tracking-tight tabular-nums text-[#292A27]">
            {value}
          </p>
        </div>
        {Icon && (
          <div
            className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border ${TONE_MAP[tone] || TONE_MAP.slate}`}
          >
            <Icon className="h-4 w-4" strokeWidth={1.75} />
          </div>
        )}
      </div>
      {(helper || badge) && (
        <div className="mt-3 flex items-center justify-between gap-2">
          {helper && <span className="text-xs text-[#77766F] leading-snug">{helper}</span>}
          {badge && <Badge variant={badgeVariant}>{badge}</Badge>}
        </div>
      )}
    </div>
  )
}
