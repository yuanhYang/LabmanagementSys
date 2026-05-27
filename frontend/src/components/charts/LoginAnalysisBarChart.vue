<template>
  <!-- 外层可设 min-width，便于弹窗内多日数据横向滚动查看 -->
  <div
    class="login-analysis-bar-chart"
    :style="wrapStyle"
  >
    <!-- ECharts 挂载节点：高度由 props 控制，宽度随父级（或 min-width）拉伸 -->
    <div
      ref="chartRef"
      class="login-analysis-bar-chart__canvas"
      :style="{ height: height }"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import * as echarts from 'echarts/core'
import type { EChartsCoreOption, ECharts } from 'echarts/core'
import { BarChart } from 'echarts/charts'
import {
  GridComponent,
  TooltipComponent,
  LegendComponent,
} from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

const props = withDefaults(
  defineProps<{
    /** X 轴类目（通常为「月/日」短格式） */
    categories: string[]
    /** 每日登录次数 */
    loginCounts: number[]
    /** 每日活跃用户数 */
    userCounts: number[]
    /** 图表区域高度 */
    height?: string
    /**
     * 图表最小宽度（像素）：多日数据时点密，弹窗内可配合横向滚动
     */
    chartMinWidth?: number
    /** 父组件在弹窗打开等时机递增，用于触发 resize */
    resizeSignal?: number
  }>(),
  {
    height: '200px',
    chartMinWidth: undefined,
    resizeSignal: 0,
  },
)

// 按需注册 ECharts 模块，减小打包体积
echarts.use([BarChart, GridComponent, TooltipComponent, LegendComponent, CanvasRenderer])

// 双系列柱状配色（蓝 / 橙）
const COLOR_LOGIN = '#41b6ff'
const COLOR_USERS = '#e86033ce'

const chartRef = ref<HTMLDivElement | null>(null)
let chartInstance: ECharts | null = null

const wrapStyle = computed(() => {
  if (props.chartMinWidth == null || props.chartMinWidth <= 0) return undefined
  return { minWidth: `${props.chartMinWidth}px`, width: '100%' }
})

function buildOption(): EChartsCoreOption {
  return {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
    },
    legend: {
      data: ['登录次数', '活跃用户'],
      bottom: 0,
      icon: 'roundRect',
      itemWidth: 12,
      itemHeight: 12,
      textStyle: { fontSize: 12 },
    },
    grid: {
      left: '2%',
      right: '2%',
      top: '10%',
      bottom: '22%',
      containLabel: true,
    },
    xAxis: {
      type: 'category',
      data: props.categories,
      axisTick: { alignWithLabel: true },
      axisLabel: { fontSize: 11, color: '#909399' },
    },
    yAxis: {
      type: 'value',
      splitLine: { show: false },
      axisLabel: { fontSize: 11, color: '#909399' },
    },
    series: [
      {
        name: '登录次数',
        type: 'bar',
        barWidth: 10,
        data: props.loginCounts,
        itemStyle: {
          color: COLOR_LOGIN,
          borderRadius: [10, 10, 0, 0],
        },
      },
      {
        name: '活跃用户',
        type: 'bar',
        barWidth: 10,
        data: props.userCounts,
        itemStyle: {
          color: COLOR_USERS,
          borderRadius: [10, 10, 0, 0],
        },
      },
    ],
  }
}

/** 无数据时释放实例，避免空画布占位 */
function disposeChart() {
  chartInstance?.dispose()
  chartInstance = null
}

/** 确保在容器与数据就绪时完成 init */
function ensureInit(): ECharts | null {
  if (!chartRef.value || !props.categories.length) return null
  if (!chartInstance) {
    chartInstance = echarts.init(chartRef.value)
  }
  return chartInstance
}

function applyOption() {
  const inst = ensureInit()
  if (!inst) {
    disposeChart()
    return
  }
  inst.setOption(buildOption(), true)
  nextTick(() => inst.resize())
}

function handleResize() {
  chartInstance?.resize()
}

watch(
  () => [props.categories, props.loginCounts, props.userCounts] as const,
  () => applyOption(),
  { deep: true },
)

watch(
  () => props.resizeSignal,
  () => {
    nextTick(() => chartInstance?.resize())
  },
)

watch(
  () => props.height,
  () => {
    nextTick(() => chartInstance?.resize())
  },
)

onMounted(() => {
  nextTick(() => {
    applyOption()
    window.addEventListener('resize', handleResize)
  })
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  disposeChart()
})
</script>

<style scoped>
.login-analysis-bar-chart {
  width: 100%;
}

.login-analysis-bar-chart__canvas {
  width: 100%;
  min-height: 120px;
}
</style>
