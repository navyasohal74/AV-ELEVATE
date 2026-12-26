import { Badge } from './Badge'

export function SectionHeader({ title, subtitle, badge, badgeVariant = 'blue', actions }) {
  return (
    <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <div className="flex flex-wrap items-center gap-2.5">
          <h1 className="text-xl font-bold tracking-tight text-[#0F172A] sm:text-2xl">
            {title}
          </h1>
          {badge && (
            <Badge variant={badgeVariant} dot>
              {badge}
            </Badge>
          )}
        </div>
        {subtitle && (
          <p className="mt-1 text-sm text-slate-500 max-w-2xl leading-relaxed">
            {subtitle}
          </p>
        )}
      </div>
      {actions && <div className="flex items-center gap-2 shrink-0">{actions}</div>}
    </div>
  )
}
