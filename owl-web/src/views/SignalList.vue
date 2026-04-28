<template>
  <div class="signal-page">
    <!-- 准确率面板 -->
    <div class="page-card accuracy-bar" v-if="accuracy">
      <div class="accuracy-stats">
        <div class="accuracy-item">
          <span class="accuracy-label">近30日信号</span>
          <span class="accuracy-value tabular-nums">{{ accuracy.total_signals }}</span>
        </div>
        <div class="accuracy-item">
          <span class="accuracy-label">已执行</span>
          <span class="accuracy-value tabular-nums">{{ accuracy.executed_signals }}</span>
        </div>
        <div class="accuracy-item">
          <span class="accuracy-label">准确率</span>
          <span class="accuracy-value tabular-nums rise">{{ (accuracy.accuracy_rate * 100).toFixed(1) }}%</span>
        </div>
      </div>
    </div>

    <!-- 筛选栏 -->
    <div class="page-card" style="margin-bottom: 16px">
      <el-row :gutter="12">
        <el-col :span="4">
          <el-select v-model="filters.direction" placeholder="方向" clearable @change="fetchSignals">
            <el-option label="全部" value="" />
            <el-option label="买入" value="buy" />
            <el-option label="卖出" value="sell" />
          </el-select>
        </el-col>
        <el-col :span="4">
          <el-select v-model="filters.strength" placeholder="强度" clearable @change="fetchSignals">
            <el-option label="全部" value="" />
            <el-option label="强" value="strong" />
            <el-option label="中" value="medium" />
            <el-option label="弱" value="weak" />
          </el-select>
        </el-col>
        <el-col :span="4">
          <el-select v-model="filters.status" placeholder="状态" clearable @change="fetchSignals">
            <el-option label="全部" value="" />
            <el-option label="待处理" value="pending" />
            <el-option label="已执行" value="executed" />
            <el-option label="已忽略" value="ignored" />
            <el-option label="已过期" value="expired" />
          </el-select>
        </el-col>
        <el-col :span="6">
          <el-input v-model="filters.fund_code" placeholder="基金代码" clearable @keyup.enter="fetchSignals" />
        </el-col>
      </el-row>
    </div>

    <!-- 信号卡片列表 -->
    <div v-loading="loading">
      <div v-if="signals.length === 0" class="empty-state page-card">
        <el-icon class="empty-icon"><Bell /></el-icon>
        <p class="empty-text">暂无信号</p>
      </div>
      <div v-else class="signal-timeline">
        <div
          v-for="sig in signals"
          :key="sig.id"
          class="signal-card page-card"
          :class="{ 'signal-buy': sig.direction === 'buy', 'signal-sell': sig.direction === 'sell' }"
        >
          <div class="signal-bar" :style="{ background: sig.direction === 'buy' ? 'var(--color-fall)' : 'var(--color-rise)' }"></div>
          <div class="signal-body">
            <div class="signal-header">
              <div class="signal-title">
                <span class="signal-fund">{{ sig.fund_name || sig.fund_code }}</span>
                <el-tag :type="sig.direction === 'buy' ? 'success' : 'danger'" size="small">
                  {{ sig.direction === 'buy' ? '买入 ▲' : '卖出 ▼' }}
                </el-tag>
                <el-tag :type="strengthTagType(sig.strength)" size="small" effect="plain">
                  {{ strengthMap[sig.strength]?.label || sig.strength }}
                </el-tag>
              </div>
              <span class="signal-time">{{ formatDateTime(sig.trigger_time) }}</span>
            </div>
            <div class="signal-reason">{{ sig.reason }}</div>
            <div class="signal-footer">
              <span class="signal-nav">触发净值: <span class="tabular-nums">{{ formatNav(sig.trigger_nav) }}</span></span>
              <div class="signal-actions" v-if="sig.status === 'pending'">
                <el-button size="small" type="success" @click="handleMark(sig.id, 'executed')">已执行 ✓</el-button>
                <el-button size="small" @click="handleMark(sig.id, 'ignored')">已忽略 ✗</el-button>
              </div>
              <el-tag v-else size="small" :type="statusTagType(sig.status)">{{ statusMap[sig.status] }}</el-tag>
            </div>
          </div>
        </div>
      </div>

      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[20, 50, 100]"
          layout="total, sizes, prev, pager, next"
          @change="fetchSignals"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useSignalStore } from '@/stores/signal'
import { formatNav, formatDateTime, strengthMap } from '@/utils/format'

const signalStore = useSignalStore()
const loading = ref(false)
const signals = ref<any[]>([])
const accuracy = ref<any>(null)
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)

const filters = reactive({
  direction: '',
  strength: '',
  status: '',
  fund_code: '',
})

const statusMap: Record<string, string> = {
  pending: '待处理',
  executed: '已执行',
  ignored: '已忽略',
  expired: '已过期',
}

function strengthTagType(s: string) {
  const map: Record<string, string> = { strong: 'danger', medium: 'warning', weak: 'info' }
  return map[s] || ''
}

function statusTagType(s: string) {
  const map: Record<string, string> = { pending: 'warning', executed: 'success', ignored: 'info', expired: '' }
  return map[s] || ''
}

async function fetchSignals() {
  loading.value = true
  try {
    const res = await signalStore.fetchSignals({
      page: page.value,
      page_size: pageSize.value,
      direction: filters.direction || undefined,
      strength: filters.strength || undefined,
      status: filters.status || undefined,
      fund_code: filters.fund_code || undefined,
    })
    signals.value = signalStore.signals
    total.value = res?.total || 0
  } finally {
    loading.value = false
  }
}

async function handleMark(id: number, status: string) {
  await signalStore.markSignal(id, status, {
    page: page.value,
    page_size: pageSize.value,
    direction: filters.direction || undefined,
    strength: filters.strength || undefined,
    status: filters.status || undefined,
    fund_code: filters.fund_code || undefined,
  })
  signals.value = signalStore.signals
  accuracy.value = signalStore.accuracy
}

onMounted(async () => {
  await fetchSignals()
  try {
    accuracy.value = await signalStore.fetchAccuracy()
  } catch { /* ignore */ }
})
</script>

<style scoped>
.signal-page {
  padding: 0;
}

.accuracy-bar {
  margin-bottom: 16px;
}

.accuracy-stats {
  display: flex;
  gap: 40px;
}

.accuracy-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.accuracy-label {
  font-size: 12px;
  color: var(--color-text-secondary);
}

.accuracy-value {
  font-size: 24px;
  font-weight: 600;
}

.signal-timeline {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.signal-card {
  display: flex;
  overflow: hidden;
  padding: 0 !important;
}

.signal-bar {
  width: 4px;
  flex-shrink: 0;
}

.signal-body {
  flex: 1;
  padding: 16px 20px;
}

.signal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.signal-title {
  display: flex;
  align-items: center;
  gap: 8px;
}

.signal-fund {
  font-weight: 600;
  font-size: 15px;
}

.signal-time {
  font-size: 12px;
  color: var(--color-text-tertiary);
}

.signal-reason {
  font-size: 13px;
  color: var(--color-text-secondary);
  margin-bottom: 12px;
  line-height: 1.5;
}

.signal-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.signal-nav {
  font-size: 13px;
  color: var(--color-text-secondary);
}

.signal-actions {
  display: flex;
  gap: 8px;
}

.pagination-wrapper {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}
</style>
