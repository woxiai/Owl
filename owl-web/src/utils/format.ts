import dayjs from 'dayjs'
import relativeTime from 'dayjs/plugin/relativeTime'
import 'dayjs/locale/zh-cn'

dayjs.extend(relativeTime)
dayjs.locale('zh-cn')

/** 格式化净值：4位小数 */
export function formatNav(value: number | string | null | undefined): string {
  if (value == null) return '--'
  return Number(value).toFixed(4)
}

/** 格式化涨跌幅：2位小数 + % */
export function formatReturn(value: number | string | null | undefined): string {
  if (value == null) return '--'
  const num = Number(value)
  const prefix = num > 0 ? '+' : ''
  return `${prefix}${(num * 100).toFixed(2)}%`
}

/** 格式化金额：千分位 */
export function formatAmount(value: number | string | null | undefined): string {
  if (value == null) return '--'
  const num = Number(value)
  if (Math.abs(num) >= 100000000) {
    return `${(num / 100000000).toFixed(2)}亿`
  }
  if (Math.abs(num) >= 10000) {
    return `${(num / 10000).toFixed(2)}万`
  }
  return num.toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

/** 格式化份额：2位小数 */
export function formatShares(value: number | string | null | undefined): string {
  if (value == null) return '--'
  return Number(value).toFixed(2)
}

/** 格式化费率：4位小数% */
export function formatRate(value: number | string | null | undefined): string {
  if (value == null) return '--'
  return `${(Number(value) * 100).toFixed(4)}%`
}

/** 格式化日期 YYYY-MM-DD */
export function formatDate(date: string | Date | null | undefined): string {
  if (!date) return '--'
  return dayjs(date).format('YYYY-MM-DD')
}

/** 格式化日期时间 YYYY-MM-DD HH:mm:ss */
export function formatDateTime(date: string | Date | null | undefined): string {
  if (!date) return '--'
  return dayjs(date).format('YYYY-MM-DD HH:mm:ss')
}

/** 相对时间（5分钟前、今天等） */
export function formatRelativeTime(date: string | Date | null | undefined): string {
  if (!date) return '--'
  return dayjs(date).fromNow()
}

/** 涨跌颜色 class */
export function getRiseFallClass(value: number | string | null | undefined): string {
  if (value == null) return ''
  const num = Number(value)
  if (num > 0) return 'rise'
  if (num < 0) return 'fall'
  return 'flat'
}

/** 日期带星期 */
export function formatDateWithWeek(date: string | Date | null | undefined): string {
  if (!date) return '--'
  const d = dayjs(date)
  const weekdays = ['日', '一', '二', '三', '四', '五', '六']
  return `${d.format('YYYY-MM-DD')}(周${weekdays[d.day()]})`
}

/** 基金类型标签映射 */
export const fundTypeMap: Record<string, string> = {
  stock: '股票型',
  mixed: '混合型',
  bond: '债券型',
  index: '指数型',
  qdii: 'QDII',
  fof: 'FOF',
  money: '货币型',
  commodity: '商品型',
  reit: 'REITs',
  other: '其他',
}

/** 信号方向标签 */
export const directionMap: Record<string, { label: string; color: string }> = {
  buy: { label: '买入', color: 'var(--color-fall)' },
  sell: { label: '卖出', color: 'var(--color-rise)' },
}

/** 信号强度标签 */
export const strengthMap: Record<string, { label: string; level: number }> = {
  strong: { label: '强', level: 3 },
  medium: { label: '中', level: 2 },
  weak: { label: '弱', level: 1 },
}
