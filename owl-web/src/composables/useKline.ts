import { ref, computed } from 'vue'
import { klineApi } from '@/api/kline'

export type KlinePeriod = 'daily' | 'weekly' | 'monthly' | 'quarterly' | 'yearly' | 'custom'

export interface KlineItem {
  date: string
  open: number
  close: number
  high: number
  low: number
  volume?: number
  nav: number
  acc_nav: number
  daily_return?: number
}

export function useKline(fundCode: string) {
  const klineData = ref<KlineItem[]>([])
  const loading = ref(false)
  const period = ref<KlinePeriod>('daily')
  const startDate = ref('')
  const endDate = ref('')
  const customDays = ref(5)

  const quickRanges: { label: string; days: number }[] = [
    { label: '1月', days: 30 },
    { label: '3月', days: 90 },
    { label: '6月', days: 180 },
    { label: '1年', days: 365 },
    { label: '3年', days: 1095 },
    { label: '5年', days: 1825 },
    { label: '全部', days: 0 },
  ]

  async function fetchKline() {
    loading.value = true
    try {
      const params: any = {
        period: period.value,
        start_date: startDate.value || undefined,
        end_date: endDate.value || undefined,
      }
      if (period.value === 'custom') {
        params.custom_days = customDays.value
      }
      const res = await klineApi.getKlineData(fundCode, params)
      klineData.value = res.data.items || []
    } finally {
      loading.value = false
    }
  }

  function setQuickRange(days: number) {
    if (days === 0) {
      startDate.value = ''
      endDate.value = ''
    } else {
      const now = new Date()
      const start = new Date(now.getTime() - days * 24 * 60 * 60 * 1000)
      startDate.value = start.toISOString().split('T')[0]
      endDate.value = now.toISOString().split('T')[0]
    }
    fetchKline()
  }

  function setPeriod(p: KlinePeriod) {
    period.value = p
    fetchKline()
  }

  /** 转换为 ECharts K线数据格式 */
  const echartsKlineData = computed(() => {
    return klineData.value.map((item) => ({
      date: item.date,
      open: item.open,
      close: item.close,
      high: item.high,
      low: item.low,
      nav: item.nav,
      accNav: item.acc_nav,
      dailyReturn: item.daily_return,
    }))
  })

  return {
    klineData,
    loading,
    period,
    startDate,
    endDate,
    customDays,
    quickRanges,
    echartsKlineData,
    fetchKline,
    setQuickRange,
    setPeriod,
  }
}
