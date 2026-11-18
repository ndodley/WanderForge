/**
 * Picks an emoji for a weather note like "Partly cloudy, 1–11°C (34–52°F), 17% chance of rain".
 * Only the conditions (the text before the first comma) are checked, so "…chance of rain"
 * at the end doesn't turn a clear day into a rainy one.
 */
export function weatherIcon(note: string): string {
  const conditions = note.split(',')[0].toLowerCase()
  if (conditions.includes('thunder')) return '⛈️'
  if (conditions.includes('snow')) return '❄️'
  if (conditions.includes('rain') || conditions.includes('drizzle') || conditions.includes('shower')) return '🌧️'
  if (conditions.includes('fog')) return '🌫️'
  if (conditions.includes('partly') || conditions.includes('mostly clear')) return '⛅'
  if (conditions.includes('overcast') || conditions.includes('cloud')) return '☁️'
  if (conditions.includes('clear') || conditions.includes('sun')) return '☀️'
  return '🌤️'
}
