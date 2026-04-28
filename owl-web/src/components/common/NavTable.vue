<template>
  <div class="nav-table">
    <el-table :data="pagedData" stripe size="small" max-height="300" v-if="navData.length > 0">
      <el-table-column prop="nav_date" label="日期" width="110" sortable />
      <el-table-column prop="nav" label="单位净值" width="110" align="right" sortable>
        <template #default="{ row }">
          <span class="tabular-nums">{{ formatNav(row.nav) }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="acc_nav" label="累计净值" width="110" align="right" sortable>
        <template #default="{ row }">
          <span class="tabular-nums">{{ formatNav(row.acc_nav) }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="daily_return" label="日涨跌幅" width="110" align="right" sortable>
        <template #default="{ row }">
          <span :class="getRiseFallClass(row.daily_return)" class="tabular-nums">
            {{ formatReturn(row.daily_return) }}
          </span>
        </template>
      </el-table-column>
      <el-table-column prop="source" label="来源" width="80" />
    </el-table>
    <div v-else class="empty-state" style="padding: 30px">
      <p class="empty-text">暂无净值数据</p>
    </div>

    <div class="table-footer" v-if="navData.length > pageSize">
      <el-pagination
        v-model:current-page="page"
        :page-size="pageSize"
        :total="navData.length"
        layout="total, prev, pager, next"
        small
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { formatNav, formatReturn, getRiseFallClass } from '@/utils/format'

const props = defineProps<{
  navData: any[]
}>()

const page = ref(1)
const pageSize = 20

const pagedData = computed(() => {
  const start = (page.value - 1) * pageSize
  return props.navData.slice(start, start + pageSize)
})
</script>

<style scoped>
.nav-table {
  margin-top: 12px;
}

.table-footer {
  margin-top: 8px;
  display: flex;
  justify-content: flex-end;
}
</style>
