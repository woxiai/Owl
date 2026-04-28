<template>
  <div class="fund-list">
    <div class="page-card">
      <div class="page-header">
        <h2>基金池</h2>
        <div class="header-actions">
          <el-input v-model="searchKeyword" placeholder="搜索基金代码/名称" prefix-icon="Search" clearable style="width: 240px" @keyup.enter="handleSearch" />
          <el-select v-model="filterType" placeholder="基金类型" clearable style="width: 140px" @change="fetchFunds">
            <el-option v-for="(label, key) in fundTypeMap" :key="key" :label="label" :value="key" />
          </el-select>
          <el-button type="primary" @click="showAddDialog = true">
            <el-icon><Plus /></el-icon>添加基金
          </el-button>
        </div>
      </div>

      <el-table :data="funds" stripe v-loading="loading" @selection-change="handleSelection">
        <el-table-column type="selection" width="40" />
        <el-table-column prop="fund_code" label="代码" width="100" fixed />
        <el-table-column prop="fund_name" label="名称" min-width="180" show-overflow-tooltip fixed />
        <el-table-column prop="fund_type" label="类型" width="100">
          <template #default="{ row }">
            <el-tag size="small" :type="fundTagType(row.fund_type)">{{ fundTypeMap[row.fund_type] || row.fund_type }}</el-tag>
          </template>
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
        <el-table-column prop="nav_last_acc" label="累计净值" width="110" align="right">
          <template #default="{ row }">{{ formatNav(row.acc_nav_last) }}</template>
        </el-table-column>
        <el-table-column label="状态" width="90" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.status !== 'normal'" size="small" type="warning">{{ statusMap[row.status] || row.status }}</el-tag>
            <span v-else style="color: var(--color-success); font-size: 12px">正常</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="$router.push(`/funds/${row.fund_code}`)">分析</el-button>
            <el-button link type="primary" @click="handleCollect(row.fund_code)">采集</el-button>
            <el-button link type="danger" @click="handleRemoveWatch(row)">移除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-wrapper">
        <div class="batch-actions" v-if="selectedFunds.length > 0">
          <el-button size="small" @click="handleBatchCollect">批量采集</el-button>
          <el-button size="small" type="danger" @click="handleBatchRemove">批量移除</el-button>
        </div>
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[20, 50, 100]"
          layout="total, sizes, prev, pager, next"
          @change="fetchFunds"
        />
      </div>
    </div>

    <!-- 添加基金弹窗 -->
    <el-dialog v-model="showAddDialog" title="添加基金" width="500px">
      <el-input v-model="addSearchKeyword" placeholder="输入基金代码或名称搜索" prefix-icon="Search" @input="handleAddSearch" />
      <div class="search-results" v-loading="addSearching">
        <div v-for="fund in searchResults" :key="fund.fund_code" class="search-item" @click="handleAddFund(fund)">
          <span class="fund-code">{{ fund.fund_code }}</span>
          <span class="fund-name">{{ fund.fund_name }}</span>
          <el-tag size="small">{{ fundTypeMap[fund.fund_type] || fund.fund_type }}</el-tag>
        </div>
        <div v-if="addSearched && searchResults.length === 0" class="empty-state" style="padding: 30px">
          <p class="empty-text">未找到相关基金</p>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { fundApi } from '@/api/fund'
import { formatNav, formatReturn, getRiseFallClass, fundTypeMap } from '@/utils/format'

const route = useRoute()

const loading = ref(false)
const funds = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const searchKeyword = ref((route.query.keyword as string) || '')
const filterType = ref('')
const selectedFunds = ref<any[]>([])

const showAddDialog = ref(false)
const addSearchKeyword = ref('')
const searchResults = ref<any[]>([])
const addSearching = ref(false)
const addSearched = ref(false)

const statusMap: Record<string, string> = {
  normal: '正常',
  suspend_buy: '暂停申购',
  suspend_all: '暂停申赎',
  liquidating: '清盘中',
  delisted: '已退市',
}

function fundTagType(type: string): '' | 'success' | 'warning' | 'info' | 'danger' {
  const map: Record<string, any> = {
    stock: 'danger', mixed: 'warning', bond: 'success', index: 'info',
    qdii: '', fof: 'info', money: 'success', commodity: 'warning', reit: '',
  }
  return map[type] || ''
}

async function fetchFunds() {
  loading.value = true
  try {
    const res = await fundApi.getWatchList({
      page: page.value,
      page_size: pageSize.value,
      keyword: searchKeyword.value || undefined,
    })
    funds.value = res.data || []
    total.value = res.total || 0
  } finally {
    loading.value = false
  }
}

function handleSearch() {
  page.value = 1
  fetchFunds()
}

function handleSelection(rows: any[]) {
  selectedFunds.value = rows
}

async function handleCollect(code: string) {
  try {
    await fundApi.collectNav(code)
    ElMessage.success('采集任务已触发')
  } catch { /* handled */ }
}

async function handleRemoveWatch(row: any) {
  await ElMessageBox.confirm(`确认移除基金 ${row.fund_name}？`, '确认')
  await fundApi.removeWatch(row.id)
  ElMessage.success('已移除')
  fetchFunds()
}

async function handleBatchCollect() {
  for (const fund of selectedFunds.value) {
    await fundApi.collectNav(fund.fund_code)
  }
  ElMessage.success('批量采集已触发')
}

async function handleBatchRemove() {
  await ElMessageBox.confirm(`确认移除 ${selectedFunds.value.length} 只基金？`, '确认')
  for (const fund of selectedFunds.value) {
    await fundApi.removeWatch(fund.id)
  }
  ElMessage.success('批量移除成功')
  fetchFunds()
}

let searchTimer: any = null
async function handleAddSearch() {
  clearTimeout(searchTimer)
  if (!addSearchKeyword.value.trim()) {
    searchResults.value = []
    addSearched.value = false
    return
  }
  searchTimer = setTimeout(async () => {
    addSearching.value = true
    addSearched.value = true
    try {
      const res = await fundApi.searchFunds(addSearchKeyword.value.trim())
      searchResults.value = res.data || []
    } finally {
      addSearching.value = false
    }
  }, 300)
}

async function handleAddFund(fund: any) {
  try {
    await fundApi.addWatch({ fund_code: fund.fund_code })
    ElMessage.success(`已添加 ${fund.fund_name}`)
    showAddDialog.value = false
    fetchFunds()
  } catch { /* handled */ }
}

onMounted(() => {
  fetchFunds()
})
</script>

<style scoped>
.fund-list {
  padding: 0;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.page-header h2 {
  font-size: 18px;
  font-weight: 600;
}

.header-actions {
  display: flex;
  gap: 12px;
  align-items: center;
}

.pagination-wrapper {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 16px;
}

.batch-actions {
  display: flex;
  gap: 8px;
}

.search-results {
  margin-top: 12px;
  max-height: 400px;
  overflow-y: auto;
}

.search-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  cursor: pointer;
  border-radius: var(--border-radius-sm);
  transition: background var(--transition-fast);
}

.search-item:hover {
  background: var(--color-fill);
}

.fund-code {
  font-family: monospace;
  color: var(--color-text-secondary);
  min-width: 70px;
}

.fund-name {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
