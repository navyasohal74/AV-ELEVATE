const VARIANTS = {
  primary:
    'bg-[#0F172A] text-white hover:bg-[#1E293B] border border-transparent shadow-xs',
  accent:
    'bg-[#2563EB] text-white hover:bg-[#1D4ED8] border border-transparent shadow-xs',
  secondary:
    'bg-white text-[#0F172A] border border-slate-200 hover:bg-slate-50 hover:border-slate-300',
  ghost:
    'bg-transparent text-slate-600 border border-transparent hover:bg-slate-100 hover:text-[#0F172A]',
  subtleViolet:
    'bg-violet-50 text-violet-700 border border-violet-200 hover:bg-violet-100',
}

const SIZES = {
  sm: 'h-8 px-3 text-xs gap-1.5',
  md: 'h-9 px-3.5 text-sm gap-2',
  lg: 'h-10 px-4 text-sm gap-2',
}

export function Button({
  children,
  variant = 'secondary',
  size = 'md',
  className = '',
  type = 'button',
  ...props
}) {
  return (
    <button
      type={type}
      className={`inline-flex items-center justify-center rounded-lg font-medium transition-colors cursor-pointer disabled:cursor-not-allowed disabled:opacity-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-500/40 ${VARIANTS[variant] || VARIANTS.secondary} ${SIZES[size] || SIZES.md} ${className}`}
      {...props}
    >
      {children}
    </button>
  )
}
