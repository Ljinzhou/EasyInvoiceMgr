import SparkMD5 from 'spark-md5'

export async function calculateFileMD5(file: File) {
  return SparkMD5.ArrayBuffer.hash(await file.arrayBuffer())
}

export interface AttachmentDraft {
  file?: File | null
  file_key?: string
  file_md5?: string
  preview_key?: string
  original_filename?: string
}

export interface InvoiceDraft extends AttachmentDraft {
  amount?: number | string | null
  invoice_number?: string
  invoice_date?: string
  invoice_tax_number?: string
  invoice_type?: string
  item_name?: string
  parse_status?: string
  parse_error?: string
}

function cents(value: InvoiceDraft['amount']) {
  const amount = Number(value)
  if (!Number.isFinite(amount) || amount <= 0 || amount >= 1e10 ||
      !/^\d+(?:\.\d{1,2})?$/.test(String(value))) return null
  return Math.round(amount * 100)
}

export function invoiceSummary(items: InvoiceDraft[]) {
  const amounts = items.map(item => cents(item.amount))
  const invalid = amounts.indexOf(null)
  const sum = amounts.reduce<number>((acc, n) => acc + (n ?? 0), 0)
  return {
    count: items.length,
    invalid,
    total: invalid === -1 && items.length ? sum / 100 : null,
    invoice_number: items.find(item => item.invoice_number)?.invoice_number || '',
    invoice_date: items.map(item => item.invoice_date).filter(Boolean).sort()[0] || '',
    invoice_tax_number: items.find(item => item.invoice_tax_number)?.invoice_tax_number || '',
    invoice_type: items.find(item => item.invoice_type)?.invoice_type || '',
    item_name: items.find(item => item.item_name)?.item_name || ''
  }
}

export function removeDraft<T>(items: T[], index: number, selected: number) {
  const [removed] = items.splice(index, 1)
  const next = selected > index ? selected - 1 : selected
  return { removed, selected: Math.max(0, Math.min(next, items.length - 1)) }
}

export function toInvoiceEntry(item: InvoiceDraft) {
  const amount = cents(item.amount)
  if (amount === null) throw new Error('请填写每张发票的价税合计，金额应大于零且最多两位小数')
  return {
    amount: amount / 100,
    invoice_number: item.invoice_number?.trim() || '',
    invoice_date: item.invoice_date || '',
    invoice_tax_number: item.invoice_tax_number?.trim() || '',
    invoice_type: item.invoice_type?.trim() || '',
    item_name: item.item_name?.trim() || '',
    parse_status: item.parse_status || 'manual',
    parse_error: item.parse_error || ''
  }
}

// 上传成功就记住文件键。任一附件失败都终止本次提交，重试时复用已上传的文件。
export async function collectUploads<T extends AttachmentDraft, R extends object = object>(
  items: T[], upload: (file: File) => Promise<AttachmentDraft>, fields?: (item: T) => R
) {
  const seen = new Set<string>()
  const entries = []
  for (const item of items) {
    const name = item.original_filename || item.file?.name || '附件'
    const details = fields ? fields(item) : {} as R
    if (!item.file_key && item.file) {
      const saved = await upload(item.file)
      if (!saved?.file_key) throw new Error(`「${name}」上传失败，请重试`)
      Object.assign(item, saved)
    }
    if (!item.file_key) throw new Error(`「${name}」缺少附件，请重新选择`)
    const hash = item.file_md5?.toLowerCase()
    if (seen.has(item.file_key) || (hash && seen.has(hash))) {
      throw new Error(`「${name}」与已选文件重复`)
    }
    if (hash) seen.add(hash)
    seen.add(item.file_key)
    entries.push({
      file_key: item.file_key, preview_key: item.preview_key || '',
      original_filename: name, file_md5: hash || '', ...details
    })
  }
  return entries
}
