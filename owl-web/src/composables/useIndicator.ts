import { ref, computed } from 'vue'
import { klineApi } from '@/api/kline'

export interface IndicatorConfig {
  name: string
  label: string
  panel: 'main' | 'sub'
  enabled: boolean
  params: Record<string, any>
}

const defaultIndicators: IndicatorConfig[] = [
  { name: 'ma', label: 'MA', panel: 'main', enabled: true, params: { periods: [5, 10, 20, 60] } },
  { name: 'ema', label: 'EMA', panel: 'main', enabled: false, params: { periods: [12, 26] } },
  { name: 'boll', label: 'BOLL', panel: 'main', enabled: false, params: { period: 20, nbdevup: 2, nbdevdn: 2 } },
  { name: 'macd', label: 'MACD', panel: 'sub', enabled: true, params: { fastperiod: 12, slowperiod: 26, signalperiod: 9 } },
  { name: 'kdj', label: 'KDJ', panel: 'sub', enabled: false, params: { fastk_period: 9, slowk_period: 3, slowd_period: 3 } },
  { name: 'rsi', label: 'RSI', panel: 'sub', enabled: false, params: { periods: [6, 12, 24] } },
  { name: 'atr', label: 'ATR', panel: 'sub', enabled: false, params: { period: 14 } },
]

export function useIndicator(fundCode: string) {
  const indicators = ref<IndicatorConfig[]>(JSON.parse(JSON.stringify(defaultIndicators)))
  const indicatorData = ref<Record<string, any>>({})
  const loading = ref(false)

  const mainIndicators = computed(() => indicators.value.filter((i) => i.panel === 'main' && i.enabled))
  const subIndicators = computed(() => indicators.value.filter((i) => i.panel === 'sub' && i.enabled))

  function toggleIndicator(name: string) {
    const indicator = indicators.value.find((i) => i.name === name)
    if (indicator) {
      indicator.enabled = !indicator.enabled
    }
  }

  function updateParams(name: string, params: Record<string, any>) {
    const indicator = indicators.value.find((i) => i.name === name)
    if (indicator) {
      indicator.params = { ...indicator.params, ...params }
    }
  }

  async function fetchIndicators(startDate?: string, endDate?: string) {
    const enabledNames = indicators.value
      .filter((i) => i.enabled)
      .map((i) => i.name)
    if (enabledNames.length === 0) return

    loading.value = true
    try {
      const paramsMap: Record<string, any> = {}
      for (const ind of indicators.value.filter((i) => i.enabled)) {
        paramsMap[ind.name] = ind.params
      }

      const res = await klineApi.getIndicators(fundCode, {
        indicators: enabledNames.join(','),
        params: JSON.stringify(paramsMap),
        start_date: startDate,
        end_date: endDate,
      })
      indicatorData.value = res.data || {}
    } finally {
      loading.value = false
    }
  }

  function resetIndicators() {
    indicators.value = JSON.parse(JSON.stringify(defaultIndicators))
    indicatorData.value = {}
  }

  return {
    indicators,
    indicatorData,
    loading,
    mainIndicators,
    subIndicators,
    toggleIndicator,
    updateParams,
    fetchIndicators,
    resetIndicators,
  }
}
