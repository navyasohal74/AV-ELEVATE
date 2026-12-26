const VARIANTS = {
  primary:
    'bg-[#805B3D] text-[#FBFAF6] hover:bg-[#6B4C33] border border-transparent shadow-xs',
  accent:
    'bg-[#A47B55] text-[#FBFAF6] hover:bg-[#805B3D] border border-transparent shadow-xs',
  secondary:
    'bg-[#FBFAF6] text-[#292A27] border border-[#D8D3C8] hover:bg-[#F7F6F1] hover:border-[#C4BEB2]',
  destructive:
    'bg-[#991B1B] text-[#FBFAF6] hover:bg-[#7F1D1D] border border-transparent shadow-xs',
  ghost:
    'bg-transparent text-[#5F5E58] border border-transparent hover:bg-[#E6E3DA] hover:text-[#292A27]',
  subtleViolet:
    'bg-[#F4ECE3] text-[#6B4C33] border border-[#DECAB5] hover:bg-[#EBDCCD]',
}

const SIZES = {
  sm: 'h-8 px-3 text-xs gap-1.5',
  md: 'h-9 px-3.5 text-[13px] gap-2',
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
      className={`inline-flex items-center justify-center rounded-lg font-medium transition-colors cursor-pointer disabled:cursor-not-allowed disabled:opacity-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#A47B55]/45 focus-visible:ring-offset-1 focus-visible:ring-offset-[#F0EEE7] ${VARIANTS[variant] || VARIANTS.secondary} ${SIZES[size] || SIZES.md} ${className}`}
      {...props}
    >
      {children}
    </button>
  )
}
