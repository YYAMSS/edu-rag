/**
 * 将 ISO 时间字符串格式化为 YYYY-MM-DD HH:mm:ss
 * - 处理 null / undefined → 返回 "-"
 */
export function formatDate(dateStr: string | null | undefined): string {
  if (!dateStr) return '-'
  const d = new Date(dateStr)
  if (isNaN(d.getTime())) return '-'
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  const h = String(d.getHours()).padStart(2, '0')
  const min = String(d.getMinutes()).padStart(2, '0')
  const s = String(d.getSeconds()).padStart(2, '0')
  return `${y}-${m}-${day} ${h}:${min}:${s}`
}

/**
 * 将字节数转为可读的文件大小字符串（B / KB / MB / GB）
 */
export function formatFileSize(bytes: number): string {
  if (bytes <= 0) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB']
  const k = 1024
  const i = Math.min(Math.floor(Math.log(bytes) / Math.log(k)), units.length - 1)
  const val = bytes / Math.pow(k, i)
  return `${i === 0 ? val : val.toFixed(1)} ${units[i]}`
}

/**
 * 将 ISO 时间字符串转为相对时间描述
 * - 刚刚 / X 分钟前 / X 小时前 / X 天前
 */
export function elapsedTime(dateStr: string): string {
  const now = Date.now()
  const past = new Date(dateStr).getTime()
  const diff = now - past
  if (diff < 60_000) return '刚刚'
  const minutes = Math.floor(diff / 60_000)
  if (minutes < 60) return `${minutes} 分钟前`
  const hours = Math.floor(diff / 3_600_000)
  if (hours < 24) return `${hours} 小时前`
  const days = Math.floor(diff / 86_400_000)
  return `${days} 天前`
}
