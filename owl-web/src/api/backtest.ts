import request, { type PaginationParams } from './request'

export const backtestApi = {
  runBacktest(data: {
    strategy_id: number
    fund_code: string
    start_date: string
    end_date: string
    initial_capital: number
    fee_discount?: number
    position_mode?: string
    simulate_t_plus_n?: boolean
    simulate_limit_buy?: boolean
    custom_params?: Record<string, any>
  }) {
    return request.post('/backtests', data)
  },

  getResult(id: number) {
    return request.get(`/backtests/${id}`)
  },

  getTradeRecords(id: number, params?: PaginationParams) {
    return request.get(`/backtests/${id}/trades`, { params })
  },

  getList(params?: PaginationParams) {
    return request.get('/backtests', { params })
  },
}
