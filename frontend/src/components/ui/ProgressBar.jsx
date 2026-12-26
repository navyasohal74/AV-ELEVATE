const BAR_TONES = {
  blue: 'bg-blue-600',
  teal: 'bg-teal-600',
  violet: 'bg-violet-600',
  amber: 'bg-amber-500',
  navy: 'bg-[#0F172A]',
}

export function ProgressBar({ value = 0, tone = 'blue', height = 'h-2', label }) {
  const clamped = Math.max(0, Math.min(100, Number(value) || 0))
  return (
    <div className="w-full">
      {label && (
        <div className="mb-1.5 flex items-center justify-between text-xs">
          <span className="font-medium text-slate-700">{label}</span>
          <span className="tabular-nums text-slate-500">{clamped}%</span>
        </div>
      )}
      <div
        className={`w-full overflow-hidden rounded-full bg-slate-100 ${height}`}
        role="progressbar"
        aria-valuenow={clamped}
        aria-valuemin={0}
        aria-valuemax={100}
      >
        <div
          className={`h-full rounded-full transition-all duration-300 ${BAR_TONES[tone] || BAR_TONES.blue}`}
          style={{ width: `${clamped}%` }}
        />
      </div>
    </div>
  )
}
