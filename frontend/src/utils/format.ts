const usd = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 })

/** 1500 -> "$1,500" */
export function formatMoney(value: number) {
  return usd.format(value)
}

/** "2026-12-01" -> "Dec 1, 2026" (dates without a time are treated as local, not UTC). */
export function formatDate(value: string) {
  const [year, month, day] = value.slice(0, 10).split('-').map(Number)
  return new Date(year, month - 1, day).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  })
}

/** "https://en.wikivoyage.org/wiki/Kyoto" -> "en.wikivoyage.org/wiki/Kyoto" (falls back to the text as given). */
export function shortUrl(url: string) {
  try {
    const { host, pathname } = new URL(url)
    return host + (pathname === '/' ? '' : decodeURI(pathname))
  } catch {
    return url
  }
}

/** 1 -> "1 day", 3 -> "3 days" */
export function plural(count: number, word: string) {
  return `${count} ${word}${count === 1 ? '' : 's'}`
}

/** Date of day N of a trip: "2026-12-01" + day 2 -> "Dec 2, 2026". Returns null without a start date. */
export function tripDayDate(startDate: string | null, dayNumber: number) {
  if (!startDate) return null
  const [year, month, day] = startDate.split('-').map(Number)
  const date = new Date(year, month - 1, day + dayNumber - 1)
  return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
}
