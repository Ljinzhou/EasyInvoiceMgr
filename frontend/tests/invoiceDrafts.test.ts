import { describe, expect, it, vi } from 'vitest'
import { useInvoiceChanges } from '../composables/useInvoiceChanges'
import { calculateFileMD5, collectUploads, invoiceSummary, removeDraft, toInvoiceEntry } from '../utils/invoiceDrafts'

describe('多发票草稿', () => {
  it('原位换票后可连续撤销移除、换票，恢复手动修改并释放新文件', () => {
    const dispose = vi.fn()
    const state = useInvoiceChanges(dispose)
    const items = [{ uid: 'a', amount: 30 }, { uid: 'b', amount: 50 }]
    state.replace(items, 0, { uid: 'c', amount: 24 })
    expect(items.map(i => i.uid)).toEqual(['c', 'b'])
    expect(invoiceSummary(items).total).toBe(74)
    state.remove(items, 0, 0)
    expect(items.map(i => i.uid)).toEqual(['b'])
    expect(state.undo(items)).toBe(0)
    expect(invoiceSummary(items).total).toBe(74)
    expect(state.undo(items)).toBe(0)
    expect(items.map(i => i.uid)).toEqual(['a', 'b'])
    expect(invoiceSummary(items).total).toBe(80)
    expect(dispose).toHaveBeenCalledExactlyOnceWith([{ uid: 'c', amount: 24 }])
    expect(state.history.value).toHaveLength(0)
  })

  it('已重新添加原文件时撤销移除不产生重复附件', () => {
    const dispose = vi.fn()
    const state = useInvoiceChanges(dispose)
    const items = [{ uid: 'a', file_md5: 'hash' }]
    state.remove(items, 0, 0)
    items.push({ uid: 'b', file_md5: 'hash' })
    expect(state.undo(items)).toBe(0)
    expect(items.map(i => i.uid)).toEqual(['b'])
    expect(dispose).toHaveBeenCalledOnce()
  })

  it('按文件内容而非文件名判重', async () => {
    const value = await calculateFileMD5(new File(['abc'], '1.pdf'))
    expect(value).toBe('900150983cd24fb0d6963f7d28e17f72')
    expect(await calculateFileMD5(new File(['abc'], '2.pdf'))).toBe(value)
  })

  it('逐张编辑、删除前项、撤销时保留当前选择和修改', () => {
    const drafts = [{ amount: 10.01, invoice_number: 'A' }, { amount: 2.02, invoice_number: 'B' }]
    drafts[1].amount = 20.02
    expect(invoiceSummary(drafts).total).toBe(30.03)
    const { selected, removed } = removeDraft(drafts, 0, 1)
    expect(selected).toBe(0)
    expect(invoiceSummary(drafts)).toMatchObject({ total: 20.02, invoice_number: 'B' })
    drafts.splice(0, 0, removed)
    expect(invoiceSummary(drafts).total).toBe(30.03)
    expect(invoiceSummary([])).toMatchObject({ total: null, invoice_number: '', invoice_date: '' })
  })

  it('不把缺失金额当成零，合计日期取最早值', () => {
    expect(invoiceSummary([{ amount: 12 }, { amount: '' }])).toMatchObject({ total: null, invalid: 1 })
    expect(invoiceSummary([{ amount: 12.333 }]).invalid).toBe(0)
    const entries = [{ amount: 0.1, invoice_date: '2026-02-12' }, { amount: 0.2, invoice_date: '2026-02-01' }]
    expect(invoiceSummary(entries)).toMatchObject({ total: 0.3, invoice_date: '2026-02-01' })
  })

  it('中途上传失败不提交部分附件，重试跳过上传成功的文件', async () => {
    const drafts = [{ file: new File(['1'], '1.png'), amount: 1 }, { file: new File(['2'], '2.png'), amount: 2 }]
    const upload = vi.fn().mockResolvedValueOnce({ file_key: 'a' }).mockResolvedValueOnce({})
      .mockResolvedValueOnce({ file_key: 'b' })
    await expect(collectUploads(drafts, upload, toInvoiceEntry)).rejects.toThrow('2.png')
    const files = await collectUploads(drafts, upload, toInvoiceEntry)
    expect(upload).toHaveBeenCalledTimes(3)
    expect(files.map(item => item.file_key)).toEqual(['a', 'b'])
    expect(files[1].amount).toBe(2)
  })

  it('拒绝重复文件、无效附件，允许同名不同内容', async () => {
    const first = { file_key: 'a', file_md5: 'abc', original_filename: '票.pdf' }
    const second = { ...first, file_key: 'b' }
    await expect(collectUploads([first, second], vi.fn())).rejects.toThrow('重复')
    await expect(collectUploads([{}], vi.fn())).rejects.toThrow('附件')
    second.file_md5 = 'xyz'
    expect(await collectUploads([first, second], vi.fn())).toHaveLength(2)
  })
})
