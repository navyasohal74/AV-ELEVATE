import { Badge } from './Badge'

export function SectionHeader({ title, subtitle, badge, badgeVariant = 'teal', actions }) {
  return (
    <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <div className="flex flex-wrap items-center gap-2.5">
          <h1 className="font-sans text-[26px] font-semibold tracking-[-0.025em] text-[#292A27] sm:text-[30px]">
            {title}
          </h1>
          {badge && (
            <Badge variant={badgeVariant} dot>
              {badge}
            </Badge>
          )}
        </div>
        {subtitle && (
          <p className="mt-1 text-sm text-[#77766F] max-w-2xl leading-relaxed">
            {subtitle}
          </p>
        )}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2 shrink-0">{actions}</div>}
    </div>
  )
}
