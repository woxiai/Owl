import request, { type PaginationParams } from './request'

export const strategyApi = {
  getList(params?: PaginationParams) {
    return request.get('/strategies', { params })
  },

  getDetail(id: number) {
    return request.get(`/strategies/${id}`)
  },

  create(data: {
    strategy_name: string
    strategy_type: string
    description?: string
    params: Record<string, any>
    script?: string
  }) {
    return request.post('/strategies', data)
  },

  update(id: number, data: Record<string, any>) {
    return request.put(`/strategies/${id}`, data)
  },

  delete(id: number) {
    return request.delete(`/strategies/${id}`)
  },
}
