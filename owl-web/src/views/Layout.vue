<template>
  <el-container class="app-layout">
    <!-- 侧边栏 -->
    <el-aside :width="isCollapsed ? '64px' : '220px'" class="app-sidebar">
      <div class="sidebar-header">
        <div v-show="!isCollapsed" class="sidebar-logo">
          <span class="logo-text">Owl</span>
        </div>
        <div v-show="isCollapsed" class="sidebar-logo-mini">O</div>
      </div>
      <el-menu
        :default-active="currentRoute"
        :collapse="isCollapsed"
        :collapse-transition="false"
        router
        class="sidebar-menu"
        background-color="transparent"
        :text-color="menuTextColor"
        :active-text-color="menuActiveColor"
      >
        <el-menu-item v-for="item in menuItems" :key="item.path" :index="item.path">
          <el-icon><component :is="item.icon" /></el-icon>
          <template #title>{{ item.title }}</template>
        </el-menu-item>
      </el-menu>
    </el-aside>

    <el-container class="main-container">
      <!-- 顶部栏 -->
      <el-header class="app-header" height="56px">
        <div class="header-left">
          <el-icon class="collapse-btn" @click="isCollapsed = !isCollapsed">
            <component :is="isCollapsed ? 'Expand' : 'Fold'" />
          </el-icon>
          <el-breadcrumb separator="/">
            <el-breadcrumb-item :to="{ path: '/' }">首页</el-breadcrumb-item>
            <el-breadcrumb-item v-if="currentTitle">{{ currentTitle }}</el-breadcrumb-item>
          </el-breadcrumb>
        </div>
        <div class="header-right">
          <el-input
            v-model="searchKeyword"
            class="global-search"
            placeholder="搜索基金代码/名称"
            prefix-icon="Search"
            clearable
            size="default"
            @keyup.enter="handleSearch"
          />
          <el-badge :value="signalStore.unreadCount" :hidden="signalStore.unreadCount === 0" :max="99">
            <el-icon class="header-icon" @click="$router.push('/signals')"><Bell /></el-icon>
          </el-badge>
          <el-icon class="header-icon" @click="toggleTheme">
            <component :is="isDark ? 'Sunny' : 'Moon'" />
          </el-icon>
          <el-dropdown trigger="click" @command="handleUserCommand">
            <div class="user-avatar">
              <el-avatar :size="32" icon="UserFilled" />
              <span class="user-name">{{ authStore.username || '用户' }}</span>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="settings">系统设置</el-dropdown-item>
                <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <!-- 内容区 -->
      <el-main class="app-main">
        <div class="content-wrapper">
          <router-view v-slot="{ Component }">
            <transition name="fade-slide" mode="out-in">
              <component :is="Component" />
            </transition>
          </router-view>
        </div>
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useThemeStore } from '@/stores/theme'
import { useSignalStore } from '@/stores/signal'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const themeStore = useThemeStore()
const signalStore = useSignalStore()

const isCollapsed = ref(localStorage.getItem('sidebarCollapsed') === 'true')
const searchKeyword = ref('')

const menuItems = [
  { path: '/dashboard', title: '仪表盘', icon: 'Odometer' },
  { path: '/funds', title: '基金池', icon: 'Coin' },
  { path: '/backtest', title: '策略回测', icon: 'DataAnalysis' },
  { path: '/signals', title: '信号中心', icon: 'Bell' },
  { path: '/portfolio', title: '持仓管理', icon: 'Wallet' },
  { path: '/settings', title: '系统设置', icon: 'Setting' },
]

const currentRoute = computed(() => route.path)
const currentTitle = computed(() => (route.meta.title as string) || '')
const isDark = computed(() => themeStore.getActualTheme() === 'dark')
const menuTextColor = computed(() => isDark.value ? 'rgba(255,255,255,0.65)' : 'rgba(0,0,0,0.65)')
const menuActiveColor = computed(() => 'var(--color-primary)')

function toggleTheme() {
  const current = themeStore.themeMode
  if (current === 'light') {
    themeStore.setTheme('dark')
  } else if (current === 'dark') {
    themeStore.setTheme('system')
  } else {
    themeStore.setTheme('light')
  }
}

function handleSearch() {
  if (searchKeyword.value.trim()) {
    router.push({ path: '/funds', query: { keyword: searchKeyword.value.trim() } })
  }
}

function handleUserCommand(command: string) {
  if (command === 'logout') {
    authStore.logout()
  } else if (command === 'settings') {
    router.push('/settings')
  }
}

onMounted(async () => {
  await authStore.fetchUser()
  const res = await signalStore.fetchSignals({ status: 'pending', page_size: 1 })
  signalStore.updateUnreadCount(res?.total || 0)
})

// 持久化侧边栏折叠状态
watch(isCollapsed, (val) => {
  localStorage.setItem('sidebarCollapsed', String(val))
})
</script>

<style scoped>
.app-layout {
  height: 100vh;
  overflow: hidden;
}

.app-sidebar {
  background: var(--color-card);
  border-right: 1px solid var(--color-border);
  transition: width var(--transition-normal);
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.sidebar-header {
  height: 56px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-bottom: 1px solid var(--color-border);
  flex-shrink: 0;
}

.sidebar-logo {
  display: flex;
  align-items: center;
  gap: 8px;
}

.logo-text {
  font-size: 22px;
  font-weight: 700;
  color: var(--color-primary);
}

.sidebar-logo-mini {
  font-size: 20px;
  font-weight: 700;
  color: var(--color-primary);
}

.sidebar-menu {
  border-right: none;
  flex: 1;
  overflow-y: auto;
}

.app-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: var(--color-card);
  border-bottom: 1px solid var(--color-border);
  padding: 0 20px;
  flex-shrink: 0;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.collapse-btn {
  font-size: 20px;
  cursor: pointer;
  color: var(--color-text-secondary);
  transition: color var(--transition-fast);
}

.collapse-btn:hover {
  color: var(--color-primary);
}

.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.global-search {
  width: 240px;
}

.header-icon {
  font-size: 20px;
  cursor: pointer;
  color: var(--color-text-secondary);
  transition: color var(--transition-fast);
}

.header-icon:hover {
  color: var(--color-primary);
}

.user-avatar {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
}

.user-name {
  font-size: 14px;
  color: var(--color-text);
}

.app-main {
  background: var(--color-bg);
  overflow-y: auto;
  padding: 20px;
}

.content-wrapper {
  max-width: var(--content-max-width);
  margin: 0 auto;
}
</style>
