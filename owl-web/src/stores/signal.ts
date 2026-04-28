import { defineStore } from 'pinia'
import { ref } from 'vue'
import { signalApi } from '@/api/signal'

export const useSignalStore = defineStore('signal', () => {
  const signals = ref<any[]>([])
  const accuracy = ref<any>(null)
  const unreadCount = ref(0)
  const loading = ref(false)

  async function fetchSignals(params?: any) {
    loading.value = true
    try {
      const res = await signalApi.getList(params)
      signals.value = res.data || []
      return res
    } finally {
      loading.value = false
    }
  }

  async function fetchAccuracy() {
    const res = await signalApi.getAccuracy()
    accuracy.value = res.data
    return res.data
  }

  async function markSignal(id: number, status: string, filterParams?: any) {
    await signalApi.mark(id, { status })
    await fetchSignals(filterParams)
    await fetchAccuracy()
  }

  function updateUnreadCount(count: number) {
    unreadCount.value = count
  }

  return {
    signals,
    accuracy,
    unreadCount,
    loading,
    fetchSignals,
    fetchAccuracy,
    markSignal,
    updateUnreadCount,
  }
})
