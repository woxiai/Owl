export type ThemeMode = 'light' | 'dark' | 'system'
export type RiseFallMode = 'cn' | 'intl'

export function applyTheme(mode: ThemeMode) {
  const html = document.documentElement
  let actualTheme: 'light' | 'dark'

  if (mode === 'system') {
    actualTheme = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
  } else {
    actualTheme = mode
  }

  if (actualTheme === 'dark') {
    html.classList.add('dark')
  } else {
    html.classList.remove('dark')
  }

  html.setAttribute('data-theme', actualTheme)
}

export function applyRiseFallMode(mode: RiseFallMode) {
  const html = document.documentElement
  html.setAttribute('data-rise-fall', mode)
}

export function watchSystemTheme(callback: (theme: 'light' | 'dark') => void) {
  const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)')
  const handler = (e: MediaQueryListEvent) => {
    callback(e.matches ? 'dark' : 'light')
  }
  mediaQuery.addEventListener('change', handler)
  return () => mediaQuery.removeEventListener('change', handler)
}
