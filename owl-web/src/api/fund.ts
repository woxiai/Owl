import request, { type PaginationParams } from './request'

export const fundApi = {
  getList(params?: PaginationParams & { keyword?: string; fund_type?: string }) {
    return request.get('/funds', { params })
  },

  getFundDetail(code: string) {
    return request.get(`/funds/${code}`)
  },

  getNavHistory(code: string, params?: { start_date?: string; end_date?: string } & PaginationParams) {
    return request.get(`/funds/${code}/nav`, { params })
  },

  collectNav(code: string) {
    return request.post(`/funds/${code}/collect`)
  },

  backfillNav(code: string, data: { start_date: string; end_date: string }) {
    return request.post(`/funds/${code}/backfill`, null, { params: data })
  },

  getWatchList(params?: PaginationParams & { keyword?: string }) {
    return request.get('/watch', { params })
  },

  addWatch(data: { fund_code: string; group_name?: string; remark?: string }) {
    return request.post('/watch', data)
  },

  removeWatch(id: number) {
    return request.delete(`/watch/${id}`)
  },

  searchFunds(keyword: string) {
    return request.get('/funds', { params: { keyword, page_size: 20 } })
  },
}
