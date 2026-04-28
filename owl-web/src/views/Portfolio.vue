<template>
  <div class="portfolio-page">
    <!-- 概览卡片 -->
    <el-row :gutter="16" class="overview-row">
      <el-col :xs="24" :sm="8" v-for="card in overviewCards" :key="card.key">
        <div class="stat-card">
          <span class="stat-label">{{ card.label }}</span>
          <span class="stat-value tabular-nums" :class="card.class">{{ card.value }}</span>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="16">
      <!-- 持仓表格 -->
      <el-col :xs="24" :lg="16">
        <div class="page-card">
          <div class="card-header">
            <h3>持仓列表</h3>
            <div class="card-actions">
              <el-button type="primary" size="small" @click="showAddDialog = true">
                <el-icon><Plus /></el-icon>添加持仓
              </el-button>
              <el-button size="small" @click="showImportDialog = true">导入</el-button>
            </div>
          </div>

          <el-table :data="portfolios" stripe v-loading="loading" size="default">
            <el-table-column prop="fund_code" label="代码" width="90" fixed />
            <el-table-column prop="fund_name" label="名称" min-width="140" show-overflow-tooltip fixed />
            <el-table-column prop="shares" label="份额" width="110" align="right">
              <template #default="{ row }">{{ formatShares(row.shares) }}</template>
            </el-table-column>
            <el-table-column prop="cost_price" label="成本净值" width="100" align="right">
              <template #default="{ row }">{{ formatNav(row.cost_price) }}</template>
            </el-table-column>
            <el-table-column prop="nav_last" label="最新净值" width="100" align="right">
              <template #default="{ row }">{{ formatNav(row.nav_last) }}</template>
            </el-table-column>
            <el-table-column prop="market_value" label="市值" width="110" align="right">
              <template #default="{ row }">{{ formatAmount(row.market_value) }}</template>
            </el-table-column>
            <el-table-column label="浮动盈亏" width="120" align="right">
              <template #default="{ row }">
                <span :class="getRiseFallClass(row.floating_pnl)" class="tabular-nums">
                  {{ formatAmount(row.floating_pnl) }}
                </span>
              </template>
            </el-table-column>
            <el-table-column label="盈亏比例" width="100" align="right">
              <template #default="{ row }">
                <span :class="getRiseFallClass(row.floating_pnl_rate)" class="tabular-nums">
                  {{ formatReturn(row.floating_pnl_rate) }}
                </span>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="150" fixed="right">
              <template #default="{ row }">
                <el-button link type="primary" size="small" @click="$router.push(`/funds/${row.fund_code}`)">分析</el-button>
                <el-button link type="primary" size="small" @click="handleEdit(row)">编辑</el-button>
                <el-button link type="danger" size="small" @click="handleDelete(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-col>

      <!-- 饼图 -->
      <el-col :xs="24" :lg="8">
        <div class="page-card">
          <h3>持仓分布</h3>
          <v-chart :option="pieOption" autoresize style="height: 320px" />
        </div>

        <div class="page-card" style="margin-top: 16px">
          <h3>收益走势</h3>
          <v-chart :option="equityOption" autoresize style="height: 240px" />
        </div>
      </el-col>
    </el-row>

    <!-- 添加持仓弹窗 -->
    <el-dialog v-model="showAddDialog" title="添加持仓" width="500px" @close="resetForm">
      <el-form ref="addFormRef" :model="addForm" :rules="addRules" label-position="top">
        <el-form-item label="基金代码" prop="fund_code">
          <el-input v-model="addForm.fund_code" placeholder="输入基金代码" />
        </el-form-item>
        <el-form-item label="份额" prop="shares">
          <el-input-number v-model="addForm.shares" :min="0.01" :precision="2" style="width: 100%" />
        </el-form-item>
        <el-form-item label="买入净值" prop="cost_price">
          <el-input-number v-model="addForm.cost_price" :min="0.0001" :precision="4" :step="0.01" style="width: 100%" />
        </el-form-item>
        <el-form-item label="买入日期" prop="buy_date">
          <el-date-picker v-model="addForm.buy_date" type="date" placeholder="选择日期" value-format="YYYY-MM-DD" style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="addForm.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddDialog = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleAdd">确认添加</el-button>
      </template>
    </el-dialog>

    <!-- 导入弹窗 -->
    <el-dialog v-model="showImportDialog" title="导入持仓" width="500px">
      <el-upload
        drag
        :auto-upload="false"
        :limit="1"
        accept=".csv,.xlsx"
        :on-change="handleFileChange"
      >
        <el-icon style="font-size: 40px; color: var(--color-text-tertiary)"><UploadFilled /></el-icon>
        <div>拖拽文件到此处，或<em>点击上传</em></div>
        <template #tip>
          <div class="el-upload__tip">支持 CSV / Excel 格式</div>
        </template>
      </el-upload>
      <template #footer>
        <el-button @click="showImportDialog = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleImport">确认导入</el-button>
      </template>
    </el-dialog>

    <!-- 编辑持仓弹窗 -->
    <el-dialog v-model="showEditDialog" title="编辑持仓" width="500px">
      <el-form label-position="top">
        <el-form-item label="份额">
          <el-input-number v-model="editForm.shares" :min="0.01" :precision="2" style="width: 100%" />
        </el-form-item>
        <el-form-item label="成本净值">
          <el-input-number v-model="editForm.cost_price" :min="0.0001" :precision="4" :step="0.01" style="width: 100%" />
        </el-form-item>
        <el-form-item label="止盈比例">
          <el-input-number v-model="editForm.target_profit_rate" :precision="4" :step="0.01" style="width: 100%" />
        </el-form-item>
        <el-form-item label="止损比例">
          <el-input-number v-model="editForm.stop_loss_rate" :precision="4" :step="0.01" style="width: 100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showEditDialog = false">取消</el-button>
        <el-button type="primary" @click="submitEdit">保存修改</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { PieChart, LineChart } from 'echarts/charts'
import { TooltipComponent, LegendComponent, GridComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import { usePortfolioStore } from '@/stores/portfolio'
import { formatNav, formatReturn, formatAmount, formatShares, getRiseFallClass } from '@/utils/format'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules } from 'element-plus'

use([PieChart, LineChart, TooltipComponent, LegendComponent, GridComponent, CanvasRenderer])

const portfolioStore = usePortfolioStore()
const loading = ref(false)
const submitting = ref(false)
const showAddDialog = ref(false)
const showImportDialog = ref(false)
const uploadFile = ref<File | null>(null)
const addFormRef = ref<FormInstance>()
const analysis = ref<any>(null)

const portfolios = computed(() => portfolioStore.portfolios)

const addForm = ref({
  fund_code: '',
  shares: 0,
  cost_price: 0,
  buy_date: '',
  remark: '',
})

const addRules: FormRules = {
  fund_code: [{ required: true, message: '请输入基金代码', trigger: 'blur' }],
  shares: [{ required: true, message: '请输入份额', trigger: 'blur' }],
  cost_price: [{ required: true, message: '请输入买入净值', trigger: 'blur' }],
  buy_date: [{ required: true, message: '请选择买入日期', trigger: 'change' }],
}

const overviewCards = computed(() => {
  const a = analysis.value
  return [
    { key: 'market-value', label: '总市值', value: a ? formatAmount(a.total_market_value) : '--', class: '' },
    { key: 'total-pnl', label: '总收益', value: a ? formatAmount(a.total_floating_pnl) : '--', class: a ? getRiseFallClass(a.total_floating_pnl) : '' },
    { key: 'total-rate', label: '总收益率', value: a ? formatReturn(a.total_floating_pnl_rate) : '--', class: a ? getRiseFallClass(a.total_floating_pnl_rate) : '' },
  ]
})

const pieOption = computed(() => {
  const data = analysis.value?.type_distribution || []
  return {
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    legend: { orient: 'vertical', right: 10, top: 'center' },
    series: [{
      type: 'pie',
      radius: ['40%', '70%'],
      center: ['40%', '50%'],
      data: data.map((d: any) => ({ name: d.type, value: d.market_value })),
      emphasis: { itemStyle: { shadowBlur: 10, shadowOffsetX: 0, shadowColor: 'rgba(0,0,0,0.3)' } },
    }],
  }
})

const equityOption = computed(() => {
  const data = analysis.value?.equity_curve || []
  const style = getComputedStyle(document.documentElement)
  const primaryColor = style.getPropertyValue('--color-primary').trim() || '#1677FF'
  return {
    tooltip: { trigger: 'axis' },
    grid: { left: 50, right: 20, top: 20, bottom: 30 },
    xAxis: { type: 'category', data: data.map((d: any) => d.date), boundaryGap: false },
    yAxis: { type: 'value', axisLabel: { formatter: (v: number) => formatAmount(v) } },
    series: [{
      type: 'line',
      data: data.map((d: any) => d.value),
      smooth: true,
      showSymbol: false,
      lineStyle: { color: primaryColor, width: 2 },
      areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: primaryColor + '33' }, { offset: 1, color: primaryColor + '03' }] } },
    }],
  }
})

async function fetchData() {
  loading.value = true
  try {
    await portfolioStore.fetchPortfolios()
    const res = await portfolioStore.fetchAnalysis()
    analysis.value = res
  } finally {
    loading.value = false
  }
}

async function handleAdd() {
  const valid = await addFormRef.value?.validate().catch(() => false)
  if (!valid) return
  submitting.value = true
  try {
    await portfolioStore.addPortfolio(addForm.value)
    ElMessage.success('添加成功')
    showAddDialog.value = false
    fetchData()
  } finally {
    submitting.value = false
  }
}

function resetForm() {
  addForm.value = { fund_code: '', shares: 0, cost_price: 0, buy_date: '', remark: '' }
}

const showEditDialog = ref(false)
const editForm = ref({ id: 0, shares: 0, cost_price: 0, target_profit_rate: 0, stop_loss_rate: 0 })

async function handleEdit(row: any) {
  editForm.value = {
    id: row.id,
    shares: row.shares,
    cost_price: row.cost_price,
    target_profit_rate: row.target_profit_rate || 0,
    stop_loss_rate: row.stop_loss_rate || 0,
  }
  showEditDialog.value = true
}

async function submitEdit() {
  try {
    const { id, ...data } = editForm.value
    await portfolioStore.updatePortfolio(id, data)
    ElMessage.success('修改成功')
    showEditDialog.value = false
    fetchData()
  } catch { /* handled */ }
}

async function handleDelete(row: any) {
  await ElMessageBox.confirm(`确认删除持仓 ${row.fund_name}？`, '确认删除', { confirmButtonText: '确认删除', type: 'warning' })
  await portfolioStore.deletePortfolio(row.id)
  ElMessage.success('已删除')
  fetchData()
}

function handleFileChange(file: any) {
  uploadFile.value = file.raw
}

async function handleImport() {
  if (!uploadFile.value) {
    ElMessage.warning('请选择文件')
    return
  }
  submitting.value = true
  try {
    await portfolioStore.importPortfolios(uploadFile.value)
    ElMessage.success('导入成功')
    showImportDialog.value = false
    fetchData()
  } finally {
    submitting.value = false
  }
}

onMounted(fetchData)
</script>

<style scoped>
.portfolio-page {
  padding: 0;
}

.overview-row {
  margin-bottom: 16px;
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
}

.card-actions {
  display: flex;
  gap: 8px;
}
</style>
