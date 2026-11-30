import { useCallback, useState } from 'react'

export type Theme = 'light' | 'dark'

/** localStorage key; index.html reads the same key before React loads. */
export const THEME_STORAGE_KEY = 'theme'

/** The theme already on the page (index.html sets it from the saved choice or the system setting). */
function currentTheme(): Theme {
  return document.documentElement.classList.contains('dark') ? 'dark' : 'light'
}

/** Light/dark theme: adds or removes the "dark" class on <html> and remembers the choice. */
export function useTheme() {
  const [theme, setTheme] = useState<Theme>(currentTheme)

  const toggleTheme = useCallback(() => {
    const next: Theme = theme === 'dark' ? 'light' : 'dark'
    document.documentElement.classList.toggle('dark', next === 'dark')
    try {
      localStorage.setItem(THEME_STORAGE_KEY, next)
    } catch {
      // Storage blocked (e.g. private mode): the theme still changes for this visit.
    }
    setTheme(next)
  }, [theme])

  return { theme, toggleTheme }
}
