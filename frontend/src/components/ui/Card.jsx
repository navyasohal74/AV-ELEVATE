export function Card({ children, className = '', interactive = false }) {
  return (
    <div
      className={`nx-card ${interactive ? 'nx-card-interactive' : ''} ${className}`}
    >
      {children}
    </div>
  )
}

export function CardHeader({ title, subtitle, action, icon: Icon, iconTone = 'slate' }) {
  const toneClasses = {
    slate: 'bg-[#F0EEE7] text-[#5F5E58] border border-[#D8D3C8]',
    blue: 'bg-[#F4ECE3] text-[#805B3D] border border-[#DECAB5]',
    saddle: 'bg-[#F4ECE3] text-[#805B3D] border border-[#DECAB5]',
    violet: 'bg-[#F4ECE3] text-[#805B3D] border border-[#DECAB5]',
    teal: 'bg-[#EBF1ED] text-[#2F523E] border border-[#C5D6CB]',
    amber: 'bg-[#F4ECE3] text-[#805B3D] border border-[#DECAB5]',
  }

  return (
    <div className="flex items-start justify-between gap-3 border-b border-[#D8D3C8]/80 px-5 py-4">
      <div className="flex items-start gap-3 min-w-0">
        {Icon && (
          <div
            className={`mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${toneClasses[iconTone] || toneClasses.slate}`}
          >
            <Icon className="h-4 w-4" strokeWidth={1.75} />
          </div>
        )}
        <div className="min-w-0">
          <h3 className="text-[15px] font-semibold text-[#292A27] truncate">{title}</h3>
          {subtitle && (
            <p className="mt-0.5 text-xs text-[#77766F] leading-relaxed">{subtitle}</p>
          )}
        </div>
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  )
}

export function CardBody({ children, className = '' }) {
  return <div className={`px-5 py-4 ${className}`}>{children}</div>
}
