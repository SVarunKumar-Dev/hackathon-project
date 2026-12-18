/** Inline line icons (24×24, stroke = text colour). Inline, so no icon font or extra requests. */
const PATHS = {
  shield: 'M12 3l7 3v5c0 4.6-3 8.3-7 10-4-1.700-7-5.400-7-10V6z M9 12l2 2 4-4',
  overview: 'M4 4h7v7H4z M13 4h7v4h-7z M13 10h7v10h-7z M4 13h7v7H4z',
  activity: 'M3 12h4l3-8 4 16 3-8h4',
  ai: 'M7 7h10v10H7z M10 3v4 M14 3v4 M10 17v4 M14 17v4 M3 10h4 M3 14h4 M17 10h4 M17 14h4',
  info: 'M12 21a9 9 0 100-18 9 9 0 000 18z M12 11v5 M12 8h.01',
  code: 'M8 7l-5 5 5 5 M16 7l5 5-5 5',
  signOut: 'M10 4H5v16h5 M15 8l4 4-4 4 M19 12H9',
  messages: 'M4 5h16v11H9l-5 4z M8 9h8 M8 12h5',
  allow: 'M12 21a9 9 0 100-18 9 9 0 000 18z M8 12l3 3 5-6',
  block: 'M12 21a9 9 0 100-18 9 9 0 000 18z M5.700 5.700l12.600 12.600',
  review: 'M12 5c5 0 8.500 4.500 9.500 7-1 2.500-4.500 7-9.500 7s-8.500-4.500-9.500-7c1-2.500 4.500-7 9.500-7z M12 15a3 3 0 100-6 3 3 0 000 6z',
  speed: 'M12 21a9 9 0 100-18 9 9 0 000 18z M12 7v5l3 2',
  language: 'M12 21a9 9 0 100-18 9 9 0 000 18z M3 12h18 M12 3c2.500 2.500 3.500 5.500 3.500 9s-1 6.500-3.500 9c-2.500-2.500-3.500-5.500-3.500-9s1-6.500 3.500-9z',
  masked: 'M6 11h12v9H6z M8.500 11V8a3.500 3.500 0 017 0v3 M12 14.500v2',
  AADHAAR: 'M7 4v0a9 9 0 0113 8c0 2-.3 3.600-.8 5 M4 12a8 8 0 01.800-3.500 M8 12a4 4 0 018 0c0 3-.500 5.500-1.700 8 M12 12c0 3.500-.800 6-2.300 8 M4.500 16.500c.300-1.300.500-2.800.500-4.500',
  PAN: 'M3 5h18v14H3z M6.500 15.500c.500-1.500 4.500-1.500 5 0 M9 12a1.700 1.700 0 100-3.400A1.700 1.700 0 009 12z M14.500 10H18 M14.500 14H18',
  PHONE: 'M8 2.500h8v19H8z M11 18.500h2',
  voice: 'M12 15a3 3 0 003-3V6a3 3 0 00-6 0v6a3 3 0 003 3z M6 11.500a6 6 0 0012 0 M12 17.500V21',
  text: 'M5 6h14 M12 6v13',
  chart: 'M4 20V4 M4 20h16 M8 16v-4 M12 16V8 M16 16v-6',
  key: 'M8 16a4 4 0 100-8 4 4 0 000 8z M12 12h9 M18 12v3',
  warning: 'M12 4l9 16H3z M12 10v4 M12 17h.01',
  empty: 'M4 13l3-8h10l3 8v6H4z M4 13h5l1 2h4l1-2h5',
} as const

export type IconName = keyof typeof PATHS

/** Decorative: the text next to it carries the meaning, so screen readers skip it. */
export function Icon({ name, size = 20 }: { name: IconName; size?: number }) {
  return (
    <svg className="icon" width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path d={PATHS[name]} />
    </svg>
  )
}
