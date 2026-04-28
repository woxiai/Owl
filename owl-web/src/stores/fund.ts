import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { fundApi } from '@/api/fund'

export const useFundStore = defineStore('fund', () => {
  const watchList = ref<any[]>([])
  const currentFund = ref<any>(null)
  const navHistory = ref<any[]>([])
  const loading = ref(false)

  const watchGroupMap = computed(() => {
    const map = new Map<string, any[]>()
    for (const item of watchList.value) {
      const group = item.group_name || '默认分组'
      if (!map.has(group)) map.set(group, [])
      map.get(group)!.push(item)
    }
    return map
  })

  async function fetchWatchList() {
    loading.value = true
    try {
      const res = await fundApi.getWatchList()
      watchList.value = res.data || []
    } finally {
      loading.value = false
    }
  }

  async function fetchFundDetail(code: string) {
    loading.value = true
    try {
      const res = await fundApi.getFundDetail(code)
      currentFund.value = res.data
    } finally {
      loading.value = false
    }
  }

  async function fetchNavHistory(code: string, startDate?: string, endDate?: string) {
    const res = await fundApi.getNavHistory(code, { start_date: startDate, end_date: endDate })
    navHistory.value = res.data || []
    return navHistory.value
  }

  async function addToWatch(fundCode: string, groupName = '默认分组') {
    await fundApi.addWatch({ fund_code: fundCode, group_name: groupName })
    await fetchWatchList()
  }

  async function removeFromWatch(id: number) {
    await fundApi.removeWatch(id)
    await fetchWatchList()
  }

  return {
    watchList,
    currentFund,
    navHistory,
    loading,
    watchGroupMap,
    fetchWatchList,
    fetchFundDetail,
    fetchNavHistory,
    addToWatch,
    removeFromWatch,
  }
})
