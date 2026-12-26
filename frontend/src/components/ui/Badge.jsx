const VARIANT_CLASSES = {
  neutral: 'bg-[#E6E3DA] text-[#4D4C46] border-[#D8D3C8]',
  blue: 'bg-[#F4ECE3] text-[#6B4C33] border-[#DECAB5]',
  saddle: 'bg-[#F4ECE3] text-[#6B4C33] border-[#DECAB5]',
  violet: 'bg-[#F4ECE3] text-[#6B4C33] border-[#DECAB5]',
  teal: 'bg-[#EBF1ED] text-[#244030] border-[#C5D6CB]',
  amber: 'bg-[#F4ECE3] text-[#6B4C33] border-[#DECAB5]',
  rose: 'bg-[#FBECEC] text-[#991B1B] border-[#E7BEBE]',
  navy: 'bg-[#292A27] text-[#FBFAF6] border-[#292A27]',
}

export function Badge({ children, variant = 'neutral', className = '', dot = false }) {
  const dotColors = {
    neutral: 'bg-[#77766F]',
    blue: 'bg-[#A47B55]',
    saddle: 'bg-[#A47B55]',
    violet: 'bg-[#A47B55]',
    teal: 'bg-[#2F523E]',
    amber: 'bg-[#A47B55]',
    rose: 'bg-[#991B1B]',
    navy: 'bg-[#FBFAF6]',
  }

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-medium leading-4 whitespace-nowrap ${VARIANT_CLASSES[variant] || VARIANT_CLASSES.neutral} ${className}`}
    >
      {dot && (
        <span
          className={`h-1.5 w-1.5 rounded-full ${dotColors[variant] || dotColors.neutral}`}
          aria-hidden="true"
        />
      )}
      {children}
    </span>
  )
}
