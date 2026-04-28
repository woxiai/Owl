import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import NProgress from 'nprogress'
import 'nprogress/nprogress.css'
import { useAuthStore } from '@/stores/auth'

NProgress.configure({ showSpinner: false })

const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { title: '登录', public: true },
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/Register.vue'),
    meta: { title: '注册', public: true },
  },
  {
    path: '/',
    component: () => import('@/views/Layout.vue'),
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/Dashboard.vue'),
        meta: { title: '仪表盘', icon: 'Odometer' },
      },
      {
        path: 'funds',
        name: 'FundList',
        component: () => import('@/views/FundList.vue'),
        meta: { title: '基金池', icon: 'Coin' },
      },
      {
        path: 'funds/:code',
        name: 'FundDetail',
        component: () => import('@/views/FundDetail.vue'),
        meta: { title: 'K线分析', icon: 'TrendCharts' },
      },
      {
        path: 'backtest',
        name: 'Backtest',
        component: () => import('@/views/Backtest.vue'),
        meta: { title: '策略回测', icon: 'DataAnalysis' },
      },
      {
        path: 'signals',
        name: 'SignalList',
        component: () => import('@/views/SignalList.vue'),
        meta: { title: '信号中心', icon: 'Bell' },
      },
      {
        path: 'portfolio',
        name: 'Portfolio',
        component: () => import('@/views/Portfolio.vue'),
        meta: { title: '持仓管理', icon: 'Wallet' },
      },
      {
        path: 'settings',
        name: 'Settings',
        component: () => import('@/views/Settings.vue'),
        meta: { title: '系统设置', icon: 'Setting' },
      },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    component: () => import('@/views/Login.vue'),
    meta: { title: '页面不存在', public: true },
    beforeEnter: (_to, _from, next) => {
      next('/login')
    },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, _from, next) => {
  NProgress.start()
  document.title = `${to.meta.title || 'Owl'} - 基金净值分析系统`

  const authStore = useAuthStore()
  if (!to.meta.public && !authStore.isLoggedIn) {
    next({ name: 'Login', query: { redirect: to.fullPath } })
  } else {
    next()
  }
})

router.afterEach(() => {
  NProgress.done()
})

export default router
