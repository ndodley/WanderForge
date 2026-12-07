import { describe, expect, it } from 'vitest'
import { formatCents, formatDate, formatMoney, plural, shortUrl, tripDayDate } from './format'

describe('format helpers', () => {
  it('formats money', () => {
    expect(formatMoney(1500)).toBe('$1,500')
    expect(formatCents(0.0412)).toBe('$0.04')
    expect(formatCents(1)).toBe('$1.00')
    expect(formatCents(0.003)).toBe('under $0.01') // a cheap AI call should not look free
    expect(formatCents(0)).toBe('$0.00')
  })

  it('formats dates without time-zone surprises', () => {
    expect(formatDate('2026-12-01')).toBe('Dec 1, 2026')
    expect(tripDayDate('2026-12-31', 2)).toBe('Jan 1, 2027') // day 2 rolls into the next year
    expect(tripDayDate(null, 1)).toBeNull()
  })

  it('shortens links and pluralizes words', () => {
    expect(shortUrl('https://en.wikivoyage.org/wiki/Kyoto')).toBe('en.wikivoyage.org/wiki/Kyoto')
    expect(shortUrl('not a link')).toBe('not a link')
    expect(plural(1, 'day')).toBe('1 day')
    expect(plural(3, 'plan')).toBe('3 plans')
  })
})
