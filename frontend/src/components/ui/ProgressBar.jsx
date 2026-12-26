const BAR_TONES = {
  blue: 'bg-[#A47B55]',
  saddle: 'bg-[#A47B55]',
  teal: 'bg-[#2F523E]',
  violet: 'bg-[#A47B55]',
  amber: 'bg-[#A47B55]',
  navy: 'bg-[#292A27]',
}

export function ProgressBar({ value = 0, tone = 'teal', height = 'h-2', label, className = '' }) {
  const clamped = Math.max(0, Math.min(100, Number(value) || 0))
  return (
    <div className={`w-full ${className}`}>
      {label && (
        <div className="mb-1.5 flex items-center justify-between text-xs">
          <span className="font-medium text-[#4D4C46]">{label}</span>
          <span className="font-mono tabular-nums text-[#77766F]">{clamped}%</span>
        </div>
      )}
      <div
        className={`w-full overflow-hidden rounded-full bg-[#E6E3DA] ${height}`}
        role="progressbar"
        aria-valuenow={clamped}
        aria-valuemin={0}
        aria-valuemax={100}
      >
        <div
          className={`h-full rounded-full transition-all duration-300 ${BAR_TONES[tone] || BAR_TONES.teal}`}
          style={{ width: `${clamped}%` }}
        />
      </div>
    </div>
  )
}
