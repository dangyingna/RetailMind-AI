import * as XLSX from 'xlsx'

function cellValue(record, column) {
  if (typeof column.exportValue === 'function') {
    return column.exportValue(record)
  }
  const key = column.dataIndex || column.key
  const value = record[key]
  if (value === null || value === undefined) return ''
  if (Array.isArray(value)) return value.join('、')
  if (typeof value === 'object') return JSON.stringify(value)
  return value
}

/**
 * 前端导出 Excel：列定义沿用表格的 columns，支持 exportValue 自定义取值。
 * @param {{ columns: Array, rows: Array, filename?: string, sheetName?: string }} options
 */
export function exportExcel({ columns, rows, filename = '导出数据', sheetName = 'Sheet1' }) {
  const usable = columns.filter((column) => column.key !== 'action' && column.title)
  const header = usable.map((column) => column.title)
  const body = rows.map((row) => usable.map((column) => cellValue(row, column)))
  const worksheet = XLSX.utils.aoa_to_sheet([header, ...body])
  worksheet['!cols'] = header.map(() => ({ wch: 18 }))
  const workbook = XLSX.utils.book_new()
  XLSX.utils.book_append_sheet(workbook, worksheet, sheetName.slice(0, 31))
  const stamp = new Date().toISOString().slice(0, 10)
  XLSX.writeFile(workbook, `${filename}_${stamp}.xlsx`)
}
