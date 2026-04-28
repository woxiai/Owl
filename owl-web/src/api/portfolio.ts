import request, { type PaginationParams } from './request'

export const portfolioApi = {
  getList(params?: PaginationParams & { status?: string }) {
    return request.get('/portfolios', { params })
  },

  create(data: {
    fund_code: string
    shares: number
    cost_price: number
    buy_date: string
    dividend_method?: string
    target_profit_rate?: number
    stop_loss_rate?: number
    remark?: string
  }) {
    return request.post('/portfolios', data)
  },

  update(id: number, data: Record<string, any>) {
    return request.put(`/portfolios/${id}`, data)
  },

  delete(id: number) {
    return request.delete(`/portfolios/${id}`)
  },

  importData(formData: FormData) {
    return request.post('/portfolios/import', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },

  getAnalysis() {
    return request.get('/portfolios/analysis')
  },

  getChanges(id: number, params?: PaginationParams) {
    return request.get(`/portfolios/${id}/changes`, { params })
  },
}
