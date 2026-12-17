const LANES = 8
const WIDTH = 34

/** One bend of a running track from above, cropped by its container. */
export default function Track({ className }) {
  return (
    <svg viewBox="0 0 600 900" preserveAspectRatio="xMinYMid slice" className={className} aria-hidden>
      <rect width="600" height="900" fill="#a81f13" />
      {Array.from({ length: LANES + 1 }, (_, i) => LANES - i).map((lane) => {
        const r = 290 + lane * WIDTH
        return (
          <rect
            key={lane}
            x={600 - r}
            y={-900}
            width={r * 2}
            height={1200 + r}
            rx={r}
            fill={lane === 0 ? '#fff' : '#c92a1c'}
            stroke="#fff"
            strokeWidth="2.5"
          />
        )
      })}
      <path d={`M${310 - LANES * WIDTH} 240H310`} stroke="#fff" strokeWidth="5" />
      {Array.from({ length: LANES }, (_, i) => (
        <text
          key={i}
          x={310 - (i + 0.5) * WIDTH}
          y="226"
          textAnchor="middle"
          fill="#fff"
          fontSize="30"
          fontWeight="700"
          style={{ fontStretch: '75%' }}
        >
          {i + 1}
        </text>
      ))}
    </svg>
  )
}
