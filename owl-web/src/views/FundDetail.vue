<template>
  <div class="fund-detail">
    <!-- 三栏布局 -->
    <div class="detail-layout">
      <!-- 左侧基金列表 -->
      <div class="left-panel">
        <el-input v-model="searchKeyword" placeholder="搜索基金" prefix-icon="Search" size="small" clearable style="margin-bottom: 8px" />
        <div class="fund-switch">
          <el-radio-group v-model="listMode" size="small">
            <el-radio-button value="watch">关注池</el-radio-button>
            <el-radio-button value="search">搜索</el-radio-button>
          </el-radio-group>
        </div>
        <div class="fund-list-scroll" v-loading="listLoading">
          <div
            v-for="fund in displayList"
            :key="fund.fund_code"
            class="fund-list-item"
            :class="{ active: fund.fund_code === fundCode }"
            @click="switchFund(fund.fund_code)"
          >
            <div class="fund-item-name">{{ fund.fund_name }}</div>
            <div class="fund-item-info">
              <span class="fund-item-code">{{ fund.fund_code }}</span>
              <span :class="getRiseFallClass(fund.daily_return)" class="tabular-nums">
                {{ formatReturn(fund.daily_return) }}
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- 中间K线主区域 -->
      <div class="center-panel">
        <div class="page-card kline-area" v-loading="klineLoading">
          <!-- 工具栏 -->
          <KlineToolbar
            :period="klinePeriod"
            :quick-ranges="quickRanges"
            @set-period="setPeriod"
            @set-range="setQuickRange"
            @toggle-line="toggleLineMode"
          />

          <!-- K线图 -->
          <div class="chart-container">
            <v-chart v-if="!isLineMode" :option="klineOption" autoresize style="height: 480px" />
            <v-chart v-else :option="lineOption" autoresize style="height: 480px" />
          </div>

          <!-- 指标面板 -->
          <IndicatorPanel
            :indicators="indicators"
            :indicator-data="indicatorData"
            @toggle="toggleIndicator"
            @update-params="updateIndicatorParams"
          />

          <!-- 净值表格 -->
          <NavTable :nav-data="navHistory" style="margin-top: 16px" />
        </div>
      </div>

      <!-- 右侧基金信息 -->
      <div class="right-panel" v-if="currentFund">
        <div class="page-card fund-info-panel">
          <h3 class="fund-info-name">{{ currentFund.fund_name }}</h3>
          <p class="fund-info-code">{{ currentFund.fund_code }}</p>
          <el-tag size="small">{{ fundTypeMap[currentFund.fund_type] || currentFund.fund_type }}</el-tag>

          <el-divider />

          <div class="info-row">
            <span class="info-label">最新净值</span>
            <span class="info-value tabular-nums">{{ formatNav(currentFund.nav_last) }}</span>
          </div>
          <div class="info-row">
            <span class="info-label">日涨跌</span>
            <span class="info-value tabular-nums" :class="getRiseFallClass(currentFund.daily_return)">
              {{ formatReturn(currentFund.daily_return) }}
            </span>
          </div>

          <el-divider content-position="left">阶段涨幅</el-divider>
          <div class="info-row" v-for="item in stageReturns" :key="item.label">
            <span class="info-label">{{ item.label }}</span>
            <span class="info-value tabular-nums" :class="getRiseFallClass(item.value)">{{ formatReturn(item.value) }}</span>
          </div>

          <el-divider content-position="left">基金信息</el-divider>
          <div class="info-row">
            <span class="info-label">基金经理</span>
            <span class="info-value">{{ currentFund.manager || '--' }}</span>
          </div>
          <div class="info-row">
            <span class="info-label">基金公司</span>
            <span class="info-value">{{ currentFund.company || '--' }}</span>
          </div>
          <div class="info-row">
            <span class="info-label">基金规模</span>
            <span class="info-value">{{ currentFund.size ? currentFund.size + '亿' : '--' }}</span>
          </div>
          <div class="info-row">
            <span class="info-label">成立日期</span>
            <span class="info-value">{{ formatDate(currentFund.establish_date) }}</span>
          </div>

          <el-divider />
          <div class="info-actions">
            <el-button size="small" type="primary" @click="handleCollect">采集净值</el-button>
            <el-button size="small" @click="handleBackfill">历史补采</el-button>
          </div>
        </div>
      </div>
    </div>

    <!-- 历史补采弹窗 -->
    <el-dialog v-model="showBackfillDialog" title="历史数据补采" width="400px">
      <el-form label-position="top">
        <el-form-item label="开始日期">
          <el-date-picker v-model="backfillForm.start_date" type="date" placeholder="选择开始日期" value-format="YYYY-MM-DD" style="width: 100%" />
        </el-form-item>
        <el-form-item label="结束日期">
          <el-date-picker v-model="backfillForm.end_date" type="date" placeholder="选择结束日期" value-format="YYYY-MM-DD" style="width: 100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showBackfillDialog = false">取消</el-button>
        <el-button type="primary" @click="submitBackfill">开始补采</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { CandlestickChart, LineChart, BarChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent, DataZoomComponent, MarkPointComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import { useFundStore } from '@/stores/fund'
import { fundApi } from '@/api/fund'
import { klineApi } from '@/api/kline'
import { signalApi } from '@/api/signal'
import { useIndicator } from '@/composables/useIndicator'
import { formatNav, formatReturn, formatDate, getRiseFallClass, fundTypeMap } from '@/utils/format'
import KlineToolbar from '@/components/kline/KlineToolbar.vue'
import IndicatorPanel from '@/components/kline/IndicatorPanel.vue'
import NavTable from '@/components/common/NavTable.vue'
import { ElMessage, ElMessageBox } from 'element-plus'

use([CandlestickChart, LineChart, BarChart, GridComponent, TooltipComponent, LegendComponent, DataZoomComponent, MarkPointComponent, CanvasRenderer])

const route = useRoute()
const router = useRouter()
const fundStore = useFundStore()

const fundCode = computed(() => route.params.code as string)
const currentFund = computed(() => fundStore.currentFund)
const navHistory = ref<any[]>([])
const klineLoading = ref(false)
const listLoading = ref(false)
const isLineMode = ref(false)
const searchKeyword = ref('')
const listMode = ref<'watch' | 'search'>('watch')
const searchResults = ref<any[]>([])
const klinePeriod = ref('daily')
const quickRanges = [
  { label: '1月', days: 30 },
  { label: '3月', days: 90 },
  { label: '6月', days: 180 },
  { label: '1年', days: 365 },
  { label: '3年', days: 1095 },
  { label: '全部', days: 0 },
]

const klineData = ref<any[]>([])
const signals = ref<any[]>([])

const {
  indicators,
  indicatorData,
  toggleIndicator,
  updateParams: updateIndicatorParams,
  fetchIndicators,
  resetIndicators,
} = useIndicator(fundCode.value)

// 当基金代码变化时重置指标
watch(fundCode, (newCode) => {
  if (newCode) {
    resetIndicators()
  }
})

const displayList = computed(() => {
  if (listMode.value === 'search' && searchKeyword.value) {
    return searchResults.value
  }
  return fundStore.watchList
})

const stageReturns = computed(() => {
  if (!currentFund.value) return []
  return [
    { label: '近1周', value: currentFund.value.weekly_return },
    { label: '近1月', value: currentFund.value.monthly_return },
    { label: '近3月', value: currentFund.value.three_month_return },
    { label: '近1年', value: currentFund.value.yearly_return },
  ]
})

const klineOption = computed(() => {
  const data = klineData.value
  if (!data.length) return {}
  const dates = data.map((d: any) => d.date)
  const ohlc = data.map((d: any) => [d.open, d.close, d.low, d.high])
  const volumes = data.map((d: any) => d.volume || 0)

  // 获取涨跌配色实际颜色值（ECharts Canvas 不支持 CSS 变量）
  const style = getComputedStyle(document.documentElement)
  const colorRise = style.getPropertyValue('--color-rise').trim() || '#F5222D'
  const colorFall = style.getPropertyValue('--color-fall').trim() || '#52C41A'

  const markPoints: any[] = signals.value.map((s: any) => ({
    coord: [s.trigger_date, s.trigger_nav],
    symbol: s.direction === 'buy' ? 'triangle' : 'path://M0,0L10,0L5,10Z',
    symbolSize: 12,
    itemStyle: { color: s.direction === 'buy' ? colorFall : colorRise },
    label: { show: false },
  }))

  return {
    tooltip: { trigger: 'axis', axisPointer: { type: 'cross' } },
    legend: { data: ['K线'] },
    grid: [
      { left: 60, right: 20, top: 30, height: '55%' },
      { left: 60, right: 20, top: '72%', height: '20%' },
    ],
    xAxis: [
      { type: 'category', data: dates, gridIndex: 0, boundaryGap: true },
      { type: 'category', data: dates, gridIndex: 1, boundaryGap: true },
    ],
    yAxis: [
      { type: 'value', gridIndex: 0, scale: true },
      { type: 'value', gridIndex: 1 },
    ],
    dataZoom: [
      { type: 'inside', xAxisIndex: [0, 1], start: 70, end: 100 },
      { type: 'slider', xAxisIndex: [0, 1], bottom: 5 },
    ],
    series: [
      {
        name: 'K线',
        type: 'candlestick',
        data: ohlc,
        xAxisIndex: 0,
        yAxisIndex: 0,
        itemStyle: {
          color: colorFall,
          color0: colorRise,
          borderColor: colorFall,
          borderColor0: colorRise,
        },
        markPoint: markPoints.length ? { data: markPoints } : undefined,
      },
    ],
  }
})

const lineOption = computed(() => {
  const data = klineData.value
  if (!data.length) return {}
  const style = getComputedStyle(document.documentElement)
  const primaryColor = style.getPropertyValue('--color-primary').trim() || '#1677FF'
  return {
    tooltip: { trigger: 'axis' },
    grid: { left: 60, right: 20, top: 30, bottom: 60 },
    xAxis: { type: 'category', data: data.map((d: any) => d.date), boundaryGap: false },
    yAxis: { type: 'value', scale: true },
    dataZoom: [
      { type: 'inside', start: 70, end: 100 },
      { type: 'slider', bottom: 5 },
    ],
    series: [{
      type: 'line',
      data: data.map((d: any) => d.close),
      smooth: true,
      showSymbol: false,
      lineStyle: { color: primaryColor, width: 2 },
      areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: primaryColor + '33' }, { offset: 1, color: primaryColor + '03' }] } },
    }],
  }
})

function setPeriod(p: string) { klinePeriod.value = p; fetchKline() }
function setQuickRange(days: number) { fetchKline(days) }
function toggleLineMode() { isLineMode.value = !isLineMode.value }

function switchFund(code: string) {
  router.push(`/funds/${code}`)
}

async function fetchKline(rangeDays?: number) {
  klineLoading.value = true
  try {
    let startDate = ''
    if (rangeDays && rangeDays > 0) {
      const d = new Date()
      d.setDate(d.getDate() - rangeDays)
      startDate = d.toISOString().split('T')[0]
    }
    const res = await klineApi.getKlineData(fundCode.value, {
      period: klinePeriod.value as any,
      start_date: startDate || undefined,
    })
    klineData.value = res.data?.bars || []
    // 同时获取指标数据
    await fetchIndicators(startDate)
    // 获取信号数据
    await fetchSignals()
  } finally {
    klineLoading.value = false
  }
}

async function fetchSignals() {
  try {
    const res = await signalApi.getList({ fund_code: fundCode.value, page_size: 50 })
    signals.value = res.data || []
  } catch { /* ignore */ }
}

async function handleCollect() {
  try {
    await fundApi.collectNav(fundCode.value)
    ElMessage.success('采集任务已触发')
  } catch { /* handled */ }
}

const showBackfillDialog = ref(false)
const backfillForm = ref({ start_date: '', end_date: '' })

function handleBackfill() {
  showBackfillDialog.value = true
}

async function submitBackfill() {
  if (!backfillForm.value.start_date || !backfillForm.value.end_date) {
    ElMessage.warning('请选择起止日期')
    return
  }
  try {
    await fundApi.backfillNav(fundCode.value, backfillForm.value)
    ElMessage.success('补采任务已触发')
    showBackfillDialog.value = false
  } catch { /* handled */ }
}

// 搜索模式：关键词改变时触发搜索
let searchTimer: any = null
watch(searchKeyword, (val) => {
  if (listMode.value !== 'search') return
  clearTimeout(searchTimer)
  if (!val.trim()) {
    searchResults.value = []
    return
  }
  searchTimer = setTimeout(async () => {
    try {
      const res = await fundApi.searchFunds(val.trim())
      searchResults.value = res.data || []
    } catch { /* ignore */ }
  }, 300)
})

watch(listMode, (mode) => {
  if (mode === 'search' && searchKeyword.value.trim()) {
    fundApi.searchFunds(searchKeyword.value.trim()).then(res => {
      searchResults.value = res.data || []
    }).catch(() => {})
  }
})

watch(fundCode, async (code) => {
  if (code) {
    await fundStore.fetchFundDetail(code)
    navHistory.value = await fundStore.fetchNavHistory(code)
    await fetchKline(365)
  }
}, { immediate: true })

onMounted(() => {
  fundStore.fetchWatchList()
})
</script>

<style scoped>
.fund-detail {
  padding: 0;
}

.detail-layout {
  display: flex;
  gap: 16px;
  align-items: flex-start;
}

.left-panel {
  width: 220px;
  flex-shrink: 0;
  background: var(--color-card);
  border-radius: var(--border-radius);
  padding: 12px;
  box-shadow: var(--shadow-sm);
}

.fund-switch {
  margin-bottom: 8px;
}

.fund-list-scroll {
  max-height: calc(100vh - 200px);
  overflow-y: auto;
}

.fund-list-item {
  padding: 8px 10px;
  border-radius: var(--border-radius-sm);
  cursor: pointer;
  transition: background var(--transition-fast);
}

.fund-list-item:hover,
.fund-list-item.active {
  background: var(--color-fill-secondary);
}

.fund-list-item.active {
  border-left: 3px solid var(--color-primary);
}

.fund-item-name {
  font-size: 13px;
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.fund-item-info {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: var(--color-text-secondary);
  margin-top: 2px;
}

.center-panel {
  flex: 1;
  min-width: 0;
}

.kline-area {
  padding: 16px;
}

.chart-container {
  margin: 12px 0;
}

.right-panel {
  width: 260px;
  flex-shrink: 0;
}

.fund-info-panel {
  padding: 16px;
  position: sticky;
  top: 76px;
}

.fund-info-name {
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 4px;
}

.fund-info-code {
  font-size: 13px;
  color: var(--color-text-secondary);
  margin-bottom: 8px;
}

.info-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 4px 0;
  font-size: 13px;
}

.info-label {
  color: var(--color-text-secondary);
}

.info-value {
  font-weight: 500;
}

.info-actions {
  display: flex;
  gap: 8px;
}

@media (max-width: 1200px) {
  .right-panel {
    display: none;
  }
}
</style>
