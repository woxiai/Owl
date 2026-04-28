import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { authApi } from '@/api/auth'
import router from '@/router'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem('token') || '')
  const refreshToken = ref(localStorage.getItem('refreshToken') || '')
  const user = ref<any>(null)

  const isLoggedIn = computed(() => !!token.value)
  const username = computed(() => user.value?.username || '')
  const riseFallMode = computed(() => user.value?.rise_fall_mode || 'cn')

  async function login(usernameVal: string, password: string) {
    const res = await authApi.login({ username: usernameVal, password })
    token.value = res.data.access_token
    refreshToken.value = res.data.refresh_token
    localStorage.setItem('token', token.value)
    localStorage.setItem('refreshToken', refreshToken.value)
    await fetchUser()
    return res
  }

  async function register(data: { username: string; password: string; email?: string; phone?: string }) {
    const res = await authApi.register(data)
    token.value = res.data.access_token
    refreshToken.value = res.data.refresh_token
    localStorage.setItem('token', token.value)
    localStorage.setItem('refreshToken', refreshToken.value)
    await fetchUser()
    return res
  }

  async function fetchUser() {
    try {
      const res = await authApi.getProfile()
      user.value = res.data
    } catch {
      logout()
    }
  }

  async function refreshAccessToken() {
    try {
      const res = await authApi.refresh(refreshToken.value)
      token.value = res.data.access_token
      localStorage.setItem('token', token.value)
    } catch {
      logout()
    }
  }

  function logout() {
    token.value = ''
    refreshToken.value = ''
    user.value = null
    localStorage.removeItem('token')
    localStorage.removeItem('refreshToken')
    router.push('/login')
  }

  return {
    token,
    refreshToken,
    user,
    isLoggedIn,
    username,
    riseFallMode,
    login,
    register,
    fetchUser,
    refreshAccessToken,
    logout,
  }
})
