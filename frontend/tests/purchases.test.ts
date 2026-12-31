import { afterEach, describe, expect, it, vi } from 'vitest'
import { effectScope, h, nextTick } from 'vue'
import { renderToString } from 'vue/server-renderer'
import AttachmentPicker from '../components/purchase/AttachmentPicker.vue'
import InvoiceEditor from '../components/purchase/InvoiceEditor.vue'
import PurchaseStats from '../components/purchase/PurchaseStats.vue'
import { usePurchaseFilters } from '../composables/usePurchaseFilters'

describe('购买页', () => {
  afterEach(() => { vi.useRealTimers() })

  it('处理附件时锁定选择和移除按钮，保留预览', async () => {
    const html = await renderToString(h(AttachmentPicker, {
      items: [{ uid: 'a', is_pdf: false, file_url: 'a.png' }], busy: true, progress: 75,
      imageUrl: (url: string) => '/uploads/' + url
    }))
    expect(html).toMatch(/<input[^>]*disabled/)
    expect(html).toMatch(/<button[^>]*file-grid-remove[^>]*disabled/)
    expect(html).toMatch(/<button[^>]*file-grid-add[^>]*disabled/)
    expect(html).toContain('/uploads/a.png')
    expect(html).toContain('<progress')
  })

  it('编辑第二张时定位第一张缺失的金额，保留当前发票号', async () => {
    const items = [{ uid: 'a', amount: null }, { uid: 'b', amount: 12, invoice_number: 'QA-B' }]
    const html = await renderToString(h(InvoiceEditor, { items, selected: 1, busy: false }))
    expect(html).toContain('请补全第 1 张金额')
    expect(html).toContain('value="QA-B"')
    expect(html).not.toContain('合计 ¥12.00')
  })

  it('区分筛选金额与项目超支金额', async () => {
    const stats = { total_amount: 50, invoice_total: 40, pending_reimburse: 12.5,
      remaining_budget: -13, total_count: 3 }
    const html = await renderToString(h(PurchaseStats, { stats, filtered: true }))
    expect(html).toContain('筛选结果')
    expect(html).toContain('¥ 50.00')
    expect(html).toContain('¥ 12.50')
    expect(html).toContain('项目超支')
    expect(html).toContain('¥ 13.00')
  })

  it('应用筛选时保留零金额，重置后清空条件', () => {
    const scope = effectScope()
    const state = scope.run(usePurchaseFilters)!
    state.filters.value.minAmount = 0
    state.filters.value.uploader = ' 张三 '
    expect(state.filterParams.value.uploader).toBeUndefined()
    state.applyFilters()
    expect(state.filterParams.value).toMatchObject({ min_amount: 0, uploader: '张三' })
    state.resetFilters()
    expect(state.filterParams.value.min_amount).toBeUndefined()
    expect(state.filterParams.value.uploader).toBeUndefined()
    scope.stop()
  })

  it('输入停止后再查名称，排序独立生效', async () => {
    vi.useFakeTimers()
    const scope = effectScope()
    const state = scope.run(usePurchaseFilters)!
    state.searchQuery.value = ' 电机 '
    state.sortBy.value = 'amount'
    state.sortAsc.value = true
    await nextTick()
    expect(state.filterParams.value.q).toBeUndefined()
    vi.advanceTimersByTime(250)
    expect(state.filterParams.value).toMatchObject({ q: '电机', sort: 'amount', order: 'asc' })
    scope.stop()
  })
})
