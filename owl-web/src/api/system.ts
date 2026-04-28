import request, { type PaginationParams } from './request'

export const systemApi = {
  getCalendar(params: { start_date: string; end_date: string; market?: string }) {
    return request.get('/system/calendar', { params })
  },

  getTasks(params?: PaginationParams & { status?: string; task_type?: string }) {
    return request.get('/system/tasks', { params })
  },

  getLogs(params?: PaginationParams & {
    module?: string
    level?: string
    start_date?: string
    end_date?: string
  }) {
    return request.get('/system/logs', { params })
  },
}
