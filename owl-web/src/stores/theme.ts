import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { ThemeMode, RiseFallMode } from '@/utils/theme'
import { applyTheme, applyRiseFallMode, watchSystemTheme } from '@/utils/theme'

export const useThemeStore = defineStore('theme', () => {
  const themeMode = ref<ThemeMode>((localStorage.getItem('themeMode') as ThemeMode) || 'system')
  const riseFallMode = ref<RiseFallMode>((localStorage.getItem('riseFallMode') as RiseFallMode) || 'cn')

  function initTheme() {
    applyTheme(themeMode.value)
    applyRiseFallMode(riseFallMode.value)

    // 监听系统主题变化
    watchSystemTheme((theme) => {
      if (themeMode.value === 'system') {
        applyTheme('system')
      }
    })
  }

  function setTheme(mode: ThemeMode) {
    themeMode.value = mode
    localStorage.setItem('themeMode', mode)
    applyTheme(mode)
  }

  function setRiseFallMode(mode: RiseFallMode) {
    riseFallMode.value = mode
    localStorage.setItem('riseFallMode', mode)
    applyRiseFallMode(mode)
  }

  function getActualTheme(): 'light' | 'dark' {
    if (themeMode.value === 'system') {
      return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
    }
    return themeMode.value
  }

  return {
    themeMode,
    riseFallMode,
    initTheme,
    setTheme,
    setRiseFallMode,
    getActualTheme,
  }
})
