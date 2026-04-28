<template>
  <div class="dashboard">
    <!-- 概览卡片 -->
    <el-row :gutter="16" class="stat-row">
      <el-col :xs="12" :sm="6" v-for="card in statCards" :key="card.key">
        <div class="stat-card" @click="card.action">
          <span class="stat-label">{{ card.label }}</span>
          <span class="stat-value tabular-nums" :class="card.class">{{ card.value }}</span>
          <span class="stat-sub">{{ card.sub }}</span>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="16">
      <!-- 收益走势 -->
      <el-col :xs="24" :lg="16">
        <div class="page-card chart-card">
          <div class="card-header">
            <h3>收益走势概览</h3>
            <el-radio-group v-model="chartRange" size="small" @change="fetchPortfolioChart">
              <el-radio-button value="30">30天</el-radio-button>
              <el-radio-button value="90">90天</el-radio-button>
              <el-radio-button value="365">1年</el-radio-button>
            </el-radio-group>
          </div>
          <v-chart :option="equityOption" autoresize style="height: 320px" />
        </div>
      </el-col>

      <!-- 最新信号 -->
      <el-col :xs="24" :lg="8">
        <div class="page-card signal-card">
          <div class="card-header">
            <h3>最新信号</h3>
            <el-button link type="primary" @click="$router.push('/signals')">查看全部</el-button>
          </div>
          <div v-if="recentSignals.length === 0" class="empty-state" style="padding: 40px 20px">
            <el-icon class="empty-icon"><Bell /></el-icon>
            <p class="empty-text">暂无信号</p>
          </div>
          <div v-else class="signal-list">
            <div
              v-for="sig in recentSignals"
              :key="sig.id"
              class="signal-item"
              :class="{ 'signal-buy': sig.direction === 'buy', 'signal-sell': sig.direction === 'sell' }"
            >
              <div class="signal-bar" :style="{ background: sig.direction === 'buy' ? 'var(--color-fall)' : 'var(--color-rise)' }"></div>
              <div class="signal-content">
                <div class="signal-top">
                  <span class="signal-fund">{{ sig.fund_name || sig.fund_code }}</span>
                  <el-tag :type="sig.direction === 'buy' ? 'success' : 'danger'" size="small">
                    {{ sig.direction === 'buy' ? '买入' : '卖出' }}
                  </el-tag>
                </div>
                <div class="signal-bottom">
                  <span class="signal-reason">{{ sig.reason }}</span>
                  <span class="signal-time">{{ formatRelativeTime(sig.trigger_time) }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- 关注基金涨跌 -->
    <div class="page-card" style="margin-top: 16px">
      <div class="card-header">
        <h3>关注基金涨跌</h3>
        <el-button link type="primary" @click="$router.push('/funds')">管理基金池</el-button>
      </div>
      <el-table :data="watchFunds" stripe v-loading="loading">
        <el-table-column prop="fund_code" label="代码" width="100" />
        <el-table-column prop="fund_name" label="名称" min-width="160" show-overflow-tooltip />
        <el-table-column prop="fund_type" label="类型" width="100">
          <template #default="{ row }">{{ fundTypeMap[row.fund_type] || row.fund_type }}</template>
        </el-table-column>
        <el-table-column prop="nav_last" label="最新净值" width="110" align="right">
          <template #default="{ row }">{{ formatNav(row.nav_last) }}</template>
        </el-table-column>
        <el-table-column label="日涨跌" width="110" align="right">
          <template #default="{ row }">
            <span :class="getRiseFallClass(row.daily_return)" class="tabular-nums">
              {{ formatReturn(row.daily_return) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="$router.push(`/funds/${row.fund_code}`)">分析</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import { useFundStore } from '@/stores/fund'
import { usePortfolioStore } from '@/stores/portfolio'
import { useSignalStore } from '@/stores/signal'
import { fundApi } from '@/api/fund'
import { portfolioApi } from '@/api/portfolio'
import { signalApi } from '@/api/signal'
import { formatNav, formatReturn, formatAmount, formatRelativeTime, getRiseFallClass, fundTypeMap } from '@/utils/format'

use([LineChart, GridComponent, TooltipComponent, LegendComponent, CanvasRenderer])

const router = useRouter()
const fundStore = useFundStore()
const portfolioStore = usePortfolioStore()
const signalStore = useSignalStore()

const loading = ref(false)
const chartRange = ref(30)
const recentSignals = ref<any[]>([])
const watchFunds = ref<any[]>([])
const portfolioAnalysis = ref<any>(null)

const statCards = computed(() => {
  const analysis = portfolioAnalysis.value
  return [
    {
      key: 'market-value',
      label: '持仓总市值',
      value: analysis ? formatAmount(analysis.total_market_value) : '--',
      sub: '最新净值计算',
      class: '',
      action: () => router.push('/portfolio'),
    },
    {
      key: 'total-profit',
      label: '总收益',
      value: analysis ? formatAmount(analysis.total_floating_pnl) : '--',
      sub: analysis?.total_floating_pnl_rate ? formatReturn(analysis.total_floating_pnl_rate) : '',
      class: analysis ? getRiseFallClass(analysis.total_floating_pnl) : '',
      action: () => router.push('/portfolio'),
    },
    {
      key: 'today-pnl',
      label: '今日盈亏',
      value: analysis ? formatAmount(analysis.today_pnl) : '--',
      sub: '今日涨跌',
      class: analysis ? getRiseFallClass(analysis.today_pnl) : '',
      action: () => router.push('/portfolio'),
    },
    {
      key: 'active-signals',
      label: '活跃信号',
      value: String(signalStore.unreadCount),
      sub: '待处理信号数',
      class: '',
      action: () => router.push('/signals'),
    },
  ]
})

const equityOption = computed(() => {
  const data = portfolioAnalysis.value?.equity_curve || []
  const style = getComputedStyle(document.documentElement)
  const primaryColor = style.getPropertyValue('--color-primary').trim() || '#1677FF'
  return {
    tooltip: { trigger: 'axis' },
    grid: { left: 60, right: 20, top: 30, bottom: 30 },
    xAxis: { type: 'category', data: data.map((d: any) => d.date), boundaryGap: false },
    yAxis: { type: 'value', scale: true, axisLabel: { formatter: (v: number) => formatAmount(v) } },
    series: [{
      type: 'line',
      data: data.map((d: any) => d.value),
      smooth: true,
      showSymbol: false,
      lineStyle: { color: primaryColor, width: 2 },
      areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: primaryColor + '4D' }, { offset: 1, color: primaryColor + '05' }] } },
    }],
  }
})

async function fetchPortfolioChart() {
  try {
    const res = await portfolioApi.getAnalysis()
    portfolioAnalysis.value = res.data
  } catch {
    // ignore
  }
}

onMounted(async () => {
  loading.value = true
  try {
    await Promise.all([
      fundStore.fetchWatchList(),
      fetchPortfolioChart(),
      signalStore.fetchSignals({ page_size: 5 }),
    ])
    watchFunds.value = fundStore.watchList
    recentSignals.value = signalStore.signals.slice(0, 5)
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.dashboard {
  padding: 0;
}

.stat-row {
  margin-bottom: 16px;
}

.stat-card {
  cursor: pointer;
  transition: box-shadow var(--transition-fast);
}

.stat-card:hover {
  box-shadow: var(--shadow-md);
}

.chart-card, .signal-card {
  margin-top: 0;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.card-header h3 {
  font-size: 16px;
  font-weight: 600;
  color: var(--color-text);
}

.signal-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.signal-item {
  display: flex;
  border-radius: var(--border-radius-sm);
  overflow: hidden;
  background: var(--color-fill);
}

.signal-bar {
  width: 4px;
  flex-shrink: 0;
}

.signal-content {
  flex: 1;
  padding: 10px 12px;
  min-width: 0;
}

.signal-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 4px;
}

.signal-fund {
  font-weight: 500;
  font-size: 13px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.signal-bottom {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.signal-reason {
  font-size: 12px;
  color: var(--color-text-tertiary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
  margin-right: 8px;
}

.signal-time {
  font-size: 11px;
  color: var(--color-text-tertiary);
  white-space: nowrap;
}
</style>
