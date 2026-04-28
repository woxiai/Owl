import request from './request'

export const authApi = {
  register(data: { username: string; password: string; email?: string; phone?: string }) {
    return request.post('/auth/register', data)
  },

  login(data: { username: string; password: string }) {
    return request.post('/auth/login', data)
  },

  refresh(refreshToken: string) {
    return request.post('/auth/refresh', { refresh_token: refreshToken })
  },

  getProfile() {
    return request.get('/auth/me')
  },

  updateProfile(data: { nickname?: string; email?: string; phone?: string; theme_preference?: string; rise_fall_mode?: string }) {
    return request.put('/auth/me', data)
  },

  changePassword(data: { old_password: string; new_password: string }) {
    return request.put('/auth/me/password', data)
  },
}
