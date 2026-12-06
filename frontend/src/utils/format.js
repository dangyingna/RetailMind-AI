/** 通用格式化工具，页面里直接用，避免每个页面重复写一遍。 */

export function formatTime(value, withSeconds = false) {
  if (!value) return '-'
  const text = String(value).replace('T', ' ')
  return withSeconds ? text.slice(0, 19) : text.slice(0, 16)
}

export function formatDate(value) {
  if (!value) return '-'
  return String(value).replace('T', ' ').slice(0, 10)
}

export function formatPrice(value) {
  if (value === null || value === undefined || value === '') return '-'
  return `¥ ${Number(value).toFixed(2)}`
}

export function formatNumber(value) {
  if (value === null || value === undefined || value === '') return '0'
  return Number(value).toLocaleString('zh-CN')
}

export function formatSize(bytes) {
  if (!bytes) return '0 B'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(2)} MB`
}

/** 用姓名生成头像底色，保证同一个人颜色稳定。 */
export function avatarColor(name = '') {
  const palette = ['#2563eb', '#0ea5e9', '#7c3aed', '#059669', '#f59e0b', '#db2777', '#0891b2']
  let total = 0
  for (let index = 0; index < name.length; index += 1) {
    total += name.charCodeAt(index)
  }
  return palette[total % palette.length]
}
