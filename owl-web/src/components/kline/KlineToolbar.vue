<template>
  <div class="kline-toolbar">
    <div class="toolbar-left">
      <!-- 周期切换 -->
      <el-radio-group v-model="currentPeriod" size="small" @change="handlePeriodChange">
        <el-radio-button value="daily">日K</el-radio-button>
        <el-radio-button value="weekly">周K</el-radio-button>
        <el-radio-button value="monthly">月K</el-radio-button>
        <el-radio-button value="quarterly">季K</el-radio-button>
        <el-radio-button value="yearly">年K</el-radio-button>
      </el-radio-group>

      <el-divider direction="vertical" />

      <!-- 快速时间范围 -->
      <el-button-group size="small">
        <el-button v-for="range in quickRanges" :key="range.days" @click="$emit('setRange', range.days)">
          {{ range.label }}
        </el-button>
      </el-button-group>
    </div>

    <div class="toolbar-right">
      <!-- 显示模式切换 -->
      <el-button-group size="small">
        <el-button :type="isCandle ? 'primary' : ''" @click="$emit('toggleLine')">K线</el-button>
        <el-button :type="!isCandle ? 'primary' : ''" @click="$emit('toggleLine')">折线</el-button>
      </el-button-group>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'

const props = defineProps<{
  period: string
  quickRanges: { label: string; days: number }[]
}>()

const emit = defineEmits<{
  setPeriod: [period: string]
  setRange: [days: number]
  toggleLine: []
}>()

const isCandle = ref(true)
const currentPeriod = computed({
  get: () => props.period,
  set: (val) => emit('setPeriod', val),
})

function handlePeriodChange(val: string) {
  emit('setPeriod', val)
}
</script>

<style scoped>
.kline-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0;
  flex-wrap: wrap;
  gap: 8px;
}

.toolbar-left,
.toolbar-right {
  display: flex;
  align-items: center;
  gap: 8px;
}
</style>
