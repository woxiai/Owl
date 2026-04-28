<template>
  <div class="backtest-page">
    <div class="backtest-layout">
      <!-- 左栏：策略参数 -->
      <div class="left-panel">
        <div class="page-card">
          <h2 class="panel-title">策略回测</h2>

          <el-form ref="formRef" :model="form" :rules="rules" label-position="top" size="default">
            <!-- 基础设置 -->
            <el-collapse v-model="activeSections">
              <el-collapse-item title="基础设置" name="basic">
                <el-form-item label="策略" prop="strategy_id">
                  <el-select v-model="form.strategy_id" placeholder="选择策略" style="width: 100%">
                    <el-option v-for="s in strategies" :key="s.id" :label="s.strategy_name" :value="s.id" />
                  </el-select>
                </el-form-item>
                <el-form-item label="基金代码" prop="fund_code">
                  <el-input v-model="form.fund_code" placeholder="如 000001" />
                </el-form-item>
                <el-form-item label="回测时间" prop="dateRange">
                  <el-date-picker v-model="form.dateRange" type="daterange" range-separator="至" start-placeholder="开始日期" end-placeholder="结束日期" value-format="YYYY-MM-DD" style="width: 100%" />
                </el-form-item>
                <el-form-item label="初始资金" prop="initial_capital">
                  <el-input-number v-model="form.initial_capital" :min="1000" :step="10000" :precision="2" style="width: 100%" />
                </el-form-item>
              </el-collapse-item>

              <!-- 费用设置 -->
              <el-collapse-item title="费用设置" name="fee">
                <el-form-item label="申购费折扣">
                  <el-select v-model="form.fee_discount" style="width: 100%">
                    <el-option label="原费率" :value="1" />
                    <el-option label="一折" :value="0.1" />
                    <el-option label="零费率" :value="0" />
                  </el-select>
                </el-form-item>
                <el-form-item label="仓位模式">
                  <el-select v-model="form.position_mode" style="width: 100%">
                    <el-option label="全仓" value="full" />
                    <el-option label="固定仓位" value="fixed" />
                    <el-option label="动态仓位" value="dynamic" />
                  </el-select>
                </el-form-item>
              </el-collapse-item>

              <!-- 高级设置 -->
              <el-collapse-item title="高级设置" name="advanced">
                <el-form-item label="模拟T+N确认">
                  <el-switch v-model="form.simulate_t_plus_n" />
                </el-form-item>
                <el-form-item label="模拟限购">
                  <el-switch v-model="form.simulate_limit_buy" />
                </el-form-item>
              </el-collapse-item>
            </el-collapse>

            <el-button type="primary" :loading="running" style="width: 100%; margin-top: 16px" @click="handleRun">
              {{ running ? `正在计算…${progress}%` : '开始回测' }}
            </el-button>
          </el-form>
        </div>
      </div>

      <!-- 右栏：回测结果 -->
      <div class="right-panel">
        <div v-if="!result && !running" class="empty-state" style="padding: 100px 20px">
          <el-icon class="empty-icon"><DataAnalysis /></el-icon>
          <p class="empty-text">配置参数并运行回测，结果将在此展示</p>
        </div>

        <template v-else>
          <!-- 指标卡片 -->
          <el-row :gutter="12" class="result-cards">
            <el-col :span="6" v-for="card in resultCards" :key="card.key">
              <div class="stat-card" :class="card.bgClass">
                <span class="stat-label">{{ card.label }}</span>
                <span class="stat-value tabular-nums">{{ card.value }}</span>
              </div>
            </el-col>
          </el-row>

          <!-- 收益/回撤图 -->
          <div class="page-card" style="margin-top: 16px">
            <h3>收益曲线 vs 回撤</h3>
            <v-chart :option="equityDrawdownOption" autoresize style="height: 360px" />
          </div>

          <!-- 交易记录 -->
          <div class="page-card" style="margin-top: 16px">
            <h3>交易记录</h3>
            <el-table :data="tradeRecords" stripe size="small" max-height="400">
              <el-table-column prop="trade_date" label="日期" width="110" />
              <el-table-column prop="direction" label="方向" width="70">
                <template #default="{ row }">
                  <el-tag :type="row.direction === 'buy' ? 'success' : 'danger'" size="small">
                    {{ row.direction === 'buy' ? '买入' : '卖出' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="nav" label="净值" width="90" align="right">
                <template #default="{ row }">{{ formatNav(row.nav) }}</template>
              </el-table-column>
              <el-table-column prop="shares" label="份额" width="100" align="right">
                <template #default="{ row }">{{ formatShares(row.shares) }}</template>
              </el-table-column>
              <el-table-column prop="amount" label="金额" width="110" align="right">
                <template #default="{ row }">{{ formatAmount(row.amount) }}</template>
              </el-table-column>
              <el-table-column prop="fee_total" label="手续费" width="90" align="right">
                <template #default="{ row }">{{ formatAmount(row.fee_total) }}</template>
              </el-table-column>
              <el-table-column prop="signal_reason" label="信号原因" min-width="160" show-overflow-tooltip />
            </el-table>
          </div>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { LineChart, BarChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import { strategyApi } from '@/api/strategy'
import { backtestApi } from '@/api/backtest'
import { formatNav, formatReturn, formatAmount, formatShares, getRiseFallClass } from '@/utils/format'
import { ElMessage, type FormInstance, type FormRules } from 'element-plus'

use([LineChart, BarChart, GridComponent, TooltipComponent, LegendComponent, CanvasRenderer])

const formRef = ref<FormInstance>()
const running = ref(false)
const progress = ref(0)
const result = ref<any>(null)
const tradeRecords = ref<any[]>([])
const strategies = ref<any[]>([])

const activeSections = ref(['basic', 'fee', 'advanced'])

const form = ref({
  strategy_id: null as number | null,
  fund_code: '',
  dateRange: [] as string[],
  initial_capital: 100000,
  fee_discount: 0.1,
  position_mode: 'full',
  simulate_t_plus_n: true,
  simulate_limit_buy: true,
})

const rules: FormRules = {
  strategy_id: [{ required: true, message: '请选择策略', trigger: 'change' }],
  fund_code: [{ required: true, message: '请输入基金代码', trigger: 'blur' }],
  dateRange: [{ required: true, message: '请选择回测时间', trigger: 'change' }],
  initial_capital: [{ required: true, message: '请输入初始资金', trigger: 'blur' }],
}

const resultCards = computed(() => {
  if (!result.value) return []
  const r = result.value
  return [
    { key: 'total_return', label: '累计收益率', value: formatReturn(r.total_return), bgClass: getRiseFallClass(r.total_return) + '-bg' },
    { key: 'annual_return', label: '年化收益率', value: formatReturn(r.annual_return), bgClass: getRiseFallClass(r.annual_return) + '-bg' },
    { key: 'max_drawdown', label: '最大回撤率', value: formatReturn(r.max_drawdown), bgClass: 'fall-bg' },
    { key: 'sharpe', label: '夏普比率', value: r.sharpe_ratio?.toFixed(4) || '--', bgClass: (r.sharpe_ratio || 0) > 0 ? 'rise-bg' : 'fall-bg' },
  ]
})

const equityDrawdownOption = computed(() => {
  if (!result.value) return {}
  const equity = result.value.equity_curve || []
  const drawdown = result.value.drawdown_curve || []
  const style = getComputedStyle(document.documentElement)
  const primaryColor = style.getPropertyValue('--color-primary').trim() || '#1677FF'
  const dangerColor = style.getPropertyValue('--color-danger').trim() || '#F5222D'
  return {
    tooltip: { trigger: 'axis' },
    legend: { data: ['策略收益', '基准收益', '回撤'] },
    grid: [
      { left: 60, right: 20, top: 40, height: '50%' },
      { left: 60, right: 20, top: '70%', height: '20%' },
    ],
    xAxis: [
      { type: 'category', data: equity.map((d: any) => d.date), gridIndex: 0 },
      { type: 'category', data: drawdown.map((d: any) => d.date), gridIndex: 1 },
    ],
    yAxis: [
      { type: 'value', gridIndex: 0, axisLabel: { formatter: (v: number) => (v * 100).toFixed(1) + '%' } },
      { type: 'value', gridIndex: 1, axisLabel: { formatter: (v: number) => (v * 100).toFixed(1) + '%' } },
    ],
    series: [
      { name: '策略收益', type: 'line', data: equity.map((d: any) => d.strategy_value), smooth: true, showSymbol: false, lineStyle: { color: primaryColor } },
      { name: '基准收益', type: 'line', data: equity.map((d: any) => d.benchmark_value), smooth: true, showSymbol: false, lineStyle: { color: '#8C8C8C', type: 'dashed' } },
      { name: '回撤', type: 'bar', data: drawdown.map((d: any) => d.value), xAxisIndex: 1, yAxisIndex: 1, itemStyle: { color: dangerColor } },
    ],
  }
})

async function handleRun() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  running.value = true
  progress.value = 0
  result.value = null
  tradeRecords.value = []

  const timer = setInterval(() => {
    progress.value = Math.min(progress.value + Math.random() * 15, 95)
  }, 500)

  try {
    const res = await backtestApi.runBacktest({
      strategy_id: form.value.strategy_id!,
      fund_code: form.value.fund_code,
      start_date: form.value.dateRange[0],
      end_date: form.value.dateRange[1],
      initial_capital: form.value.initial_capital,
      fee_discount: form.value.fee_discount,
      position_mode: form.value.position_mode,
      simulate_t_plus_n: form.value.simulate_t_plus_n,
      simulate_limit_buy: form.value.simulate_limit_buy,
    })

    const backtestId = res.data.id || res.data
    const detail = await backtestApi.getResult(backtestId)
    result.value = detail.data

    const trades = await backtestApi.getTradeRecords(backtestId)
    tradeRecords.value = trades.data?.items || trades.data || []

    progress.value = 100
    ElMessage.success('回测完成')
  } catch {
    // handled
  } finally {
    clearInterval(timer)
    running.value = false
  }
}

onMounted(async () => {
  const res = await strategyApi.getList()
  strategies.value = res.data?.items || res.data || []
})
</script>

<style scoped>
.backtest-page {
  padding: 0;
}

.backtest-layout {
  display: flex;
  gap: 16px;
  align-items: flex-start;
}

.left-panel {
  width: 380px;
  flex-shrink: 0;
  position: sticky;
  top: 20px;
}

.right-panel {
  flex: 1;
  min-width: 0;
}

.panel-title {
  font-size: 18px;
  font-weight: 600;
  margin-bottom: 16px;
}

.result-cards {
  margin: 0;
}

.result-cards .stat-card {
  text-align: center;
}
</style>
