import request from './request'

export const klineApi = {
  getKlineData(code: string, params: {
    period?: 'daily' | 'weekly' | 'monthly' | 'quarterly' | 'yearly' | 'custom'
    start_date?: string
    end_date?: string
    custom_days?: number
  }) {
    return request.get(`/funds/${code}/kline`, { params })
  },

  getIndicators(code: string, params: {
    indicators?: string
    params?: string
    start_date?: string
    end_date?: string
  }) {
    return request.get(`/funds/${code}/indicators`, { params })
  },

  compareFunds(code: string, params: {
    codes: string
    start_date?: string
    end_date?: string
  }) {
    return request.get(`/funds/${code}/compare`, { params })
  },
}
