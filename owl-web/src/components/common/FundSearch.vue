<template>
  <div class="fund-search">
    <el-select
      v-model="selectedCode"
      filterable
      remote
      reserve-keyword
      placeholder="搜索基金代码/名称"
      :remote-method="handleSearch"
      :loading="loading"
      value-key="fund_code"
      @change="handleChange"
    >
      <el-option
        v-for="fund in results"
        :key="fund.fund_code"
        :label="`${fund.fund_code} ${fund.fund_name}`"
        :value="fund.fund_code"
      >
        <div class="search-option">
          <span class="code">{{ fund.fund_code }}</span>
          <span class="name">{{ fund.fund_name }}</span>
          <el-tag size="small" v-if="fund.fund_type">{{ fundTypeMap[fund.fund_type] }}</el-tag>
        </div>
      </el-option>
    </el-select>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { fundApi } from '@/api/fund'
import { fundTypeMap } from '@/utils/format'

const props = defineProps<{
  modelValue?: string
}>()

const emit = defineEmits<{
  'update:modelValue': [value: string]
  select: [fund: any]
}>()

const selectedCode = ref(props.modelValue || '')
const results = ref<any[]>([])
const loading = ref(false)

let timer: any = null

async function handleSearch(query: string) {
  if (!query) {
    results.value = []
    return
  }
  clearTimeout(timer)
  timer = setTimeout(async () => {
    loading.value = true
    try {
      const res = await fundApi.searchFunds(query)
      results.value = res.data.items || []
    } finally {
      loading.value = false
    }
  }, 300)
}

function handleChange(code: string) {
  emit('update:modelValue', code)
  const fund = results.value.find((f) => f.fund_code === code)
  if (fund) emit('select', fund)
}
</script>

<style scoped>
.search-option {
  display: flex;
  align-items: center;
  gap: 8px;
}

.search-option .code {
  font-family: monospace;
  color: var(--color-text-secondary);
  min-width: 70px;
}

.search-option .name {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
