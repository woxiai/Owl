import { defineStore } from 'pinia'
import { ref } from 'vue'
import { portfolioApi } from '@/api/portfolio'

export const usePortfolioStore = defineStore('portfolio', () => {
  const portfolios = ref<any[]>([])
  const analysis = ref<any>(null)
  const loading = ref(false)

  async function fetchPortfolios() {
    loading.value = true
    try {
      const res = await portfolioApi.getList()
      portfolios.value = res.data?.items || res.data || []
    } finally {
      loading.value = false
    }
  }

  async function fetchAnalysis() {
    const res = await portfolioApi.getAnalysis()
    analysis.value = res.data
    return res.data
  }

  async function addPortfolio(data: any) {
    await portfolioApi.create(data)
    await fetchPortfolios()
  }

  async function updatePortfolio(id: number, data: any) {
    await portfolioApi.update(id, data)
    await fetchPortfolios()
  }

  async function deletePortfolio(id: number) {
    await portfolioApi.delete(id)
    await fetchPortfolios()
  }

  async function importPortfolios(file: File) {
    const formData = new FormData()
    formData.append('file', file)
    await portfolioApi.importData(formData)
    await fetchPortfolios()
  }

  return {
    portfolios,
    analysis,
    loading,
    fetchPortfolios,
    fetchAnalysis,
    addPortfolio,
    updatePortfolio,
    deletePortfolio,
    importPortfolios,
  }
})
