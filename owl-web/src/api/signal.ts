import request, { type PaginationParams } from './request'

export const signalApi = {
  getList(params?: PaginationParams & {
    fund_code?: string
    status?: string
    direction?: string
    strength?: string
  }) {
    return request.get('/signals', { params })
  },

  mark(id: number, data: { status: string }) {
    return request.put(`/signals/${id}/mark`, data)
  },

  getAccuracy(params?: { strategy_id?: number; days?: number }) {
    return request.get('/signals/accuracy', { params })
  },

  getPushConfigs() {
    return request.get('/signals/push-config')
  },

  updatePushConfig(data: { channel: string; enabled?: boolean; config?: Record<string, any> }) {
    return request.put('/signals/push-config', data)
  },
}
