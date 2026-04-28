<template>
  <div class="indicator-panel">
    <div class="indicator-tabs">
      <span class="panel-label">指标</span>
      <div class="indicator-group">
        <span class="group-label">主图</span>
        <el-check-tag
          v-for="ind in mainIndicators"
          :key="ind.name"
          :checked="ind.enabled"
          @change="$emit('toggle', ind.name)"
          style="margin-right: 6px"
        >
          {{ ind.label }}
        </el-check-tag>
      </div>
      <el-divider direction="vertical" />
      <div class="indicator-group">
        <span class="group-label">副图</span>
        <el-check-tag
          v-for="ind in subIndicators"
          :key="ind.name"
          :checked="ind.enabled"
          @change="$emit('toggle', ind.name)"
          style="margin-right: 6px"
        >
          {{ ind.label }}
        </el-check-tag>
      </div>
    </div>

    <!-- 指标数据展示 -->
    <div class="indicator-values" v-if="hasData">
      <div v-for="ind in enabledIndicators" :key="ind.name" class="indicator-item">
        <span class="ind-label">{{ ind.label }}:</span>
        <span class="ind-values">
          <template v-if="ind.name === 'ma' || ind.name === 'ema'">
            <span v-for="p in ind.params?.periods || []" :key="p" class="ind-val">
              MA{{ p }}={{ formatValue(indicatorData[ind.name]?.[`ma${p}`]?.slice(-1)[0]) }}
            </span>
          </template>
          <template v-else-if="ind.name === 'macd'">
            <span class="ind-val">DIF={{ formatValue(indicatorData.macd?.dif?.slice(-1)[0]) }}</span>
            <span class="ind-val">DEA={{ formatValue(indicatorData.macd?.dea?.slice(-1)[0]) }}</span>
            <span class="ind-val">MACD={{ formatValue(indicatorData.macd?.histogram?.slice(-1)[0]) }}</span>
          </template>
          <template v-else-if="ind.name === 'kdj'">
            <span class="ind-val">K={{ formatValue(indicatorData.kdj?.k?.slice(-1)[0]) }}</span>
            <span class="ind-val">D={{ formatValue(indicatorData.kdj?.d?.slice(-1)[0]) }}</span>
            <span class="ind-val">J={{ formatValue(indicatorData.kdj?.j?.slice(-1)[0]) }}</span>
          </template>
          <template v-else-if="ind.name === 'rsi'">
            <span v-for="p in ind.params?.periods || []" :key="p" class="ind-val">
              RSI{{ p }}={{ formatValue(indicatorData.rsi?.[`rsi${p}`]?.slice(-1)[0]) }}
            </span>
          </template>
          <template v-else-if="ind.name === 'boll'">
            <span class="ind-val">UP={{ formatValue(indicatorData.boll?.upper?.slice(-1)[0]) }}</span>
            <span class="ind-val">MID={{ formatValue(indicatorData.boll?.middle?.slice(-1)[0]) }}</span>
            <span class="ind-val">LOW={{ formatValue(indicatorData.boll?.lower?.slice(-1)[0]) }}</span>
          </template>
          <template v-else-if="ind.name === 'atr'">
            <span class="ind-val">ATR={{ formatValue(indicatorData.atr?.atr?.slice(-1)[0]) }}</span>
          </template>
        </span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

export interface IndicatorConfig {
  name: string
  label: string
  panel: 'main' | 'sub'
  enabled: boolean
  params: Record<string, any>
}

const props = defineProps<{
  indicators: IndicatorConfig[]
  indicatorData: Record<string, any>
}>()

defineEmits<{
  toggle: [name: string]
  updateParams: [name: string, params: Record<string, any>]
}>()

const mainIndicators = computed(() => props.indicators.filter((i) => i.panel === 'main'))
const subIndicators = computed(() => props.indicators.filter((i) => i.panel === 'sub'))
const enabledIndicators = computed(() => props.indicators.filter((i) => i.enabled))
const hasData = computed(() => Object.keys(props.indicatorData).length > 0)

function formatValue(val: number | undefined | null): string {
  if (val == null || isNaN(val)) return '--'
  return val.toFixed(4)
}
</script>

<style scoped>
.indicator-panel {
  padding: 12px 0;
  border-top: 1px solid var(--color-border);
}

.indicator-tabs {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.panel-label {
  font-weight: 600;
  font-size: 13px;
  color: var(--color-text);
}

.group-label {
  font-size: 12px;
  color: var(--color-text-tertiary);
  margin-right: 4px;
}

.indicator-group {
  display: flex;
  align-items: center;
  gap: 4px;
}

.indicator-values {
  display: flex;
  gap: 16px;
  margin-top: 8px;
  font-size: 12px;
  flex-wrap: wrap;
}

.indicator-item {
  display: flex;
  align-items: center;
  gap: 4px;
}

.ind-label {
  font-weight: 500;
  color: var(--color-text-secondary);
}

.ind-values {
  display: flex;
  gap: 6px;
}

.ind-val {
  color: var(--color-text-secondary);
  font-variant-numeric: tabular-nums;
}
</style>
