/**
 * AV Elevate monogram logo (by AceVector) — Graphite, Warm Stone & Saddle system.
 * Uses crisp solid fills matching Reference Image 1 (warm off-white badge on Graphite sidebar).
 */
export function BrandMark({ size = 'md', darkSurface = false, className = '' }) {
  const dims = size === 'lg' ? 'h-10 w-10' : size === 'sm' ? 'h-7 w-7' : 'h-8 w-8'

  return (
    <svg
      viewBox="0 0 64 64"
      fill="none"
      className={`${dims} shrink-0 ${className}`}
      aria-hidden="true"
    >
      <rect
        width="64"
        height="64"
        rx="12"
        fill={darkSurface ? '#FBFAF6' : '#292A27'}
      />
      <path
        d="M13 45L23.2 19H28.4L35.7 45H30.5L28.8 38.8H21.9L20.1 45H13ZM23.2 34.1H27.5L25.4 25.8L23.2 34.1Z"
        fill={darkSurface ? '#292A27' : '#FBFAF6'}
      />
      <path
        d="M35.2 19H40.8L45.1 36.8L49.5 19H54.9L47.6 45H42.8L35.2 19Z"
        fill={darkSurface ? '#805B3D' : '#A47B55'}
      />
    </svg>
  )
}

export function BrandLogo({
  compact = false,
  darkSurface = false,
  size = 'md',
}) {
  return (
    <span className="inline-flex items-center gap-2.5 min-w-0">
      <BrandMark size={size} darkSurface={darkSurface} />
      {!compact && (
        <span className="leading-tight min-w-0 text-left">
          <span
            className={`block font-sans font-semibold tracking-tight truncate ${
              size === 'lg' ? 'text-[18px]' : 'text-[15px]'
            } ${darkSurface ? 'text-[#FBFAF6]' : 'text-[#292A27]'}`}
          >
            AV Elevate
          </span>
          <span
            className={`block text-[11px] font-normal truncate ${
              darkSurface ? 'text-[#B5B2A8]' : 'text-[#77766F]'
            }`}
          >
            by AceVector
          </span>
        </span>
      )}
    </span>
  )
}
