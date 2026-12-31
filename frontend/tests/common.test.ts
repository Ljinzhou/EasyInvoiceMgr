import { describe, expect, it } from 'vitest'
import { h } from 'vue'
import { renderToString } from 'vue/server-renderer'
import ConfirmDialog from '../components/common/ConfirmDialog.vue'
import PagePagination from '../components/common/PagePagination.vue'

describe('共享页面控件', () => {
  it('无记录时隐藏分页，单页时保留条数选择并禁用跳转', async () => {
    const render = (total: number) => renderToString(h(PagePagination, { page: 1, pages: 1, total, pageSize: 20 }))
    expect(await render(0)).not.toContain('<nav')
    const html = await render(10)
    expect(html).toContain('每页条数')
    expect(html.match(/<button[^>]*disabled/g)).toHaveLength(4)
  })

  it('恢复数据期间保留进度提示并锁定取消和确认按钮', async () => {
    const html = await renderToString(h(ConfirmDialog, {
      title: '确认数据恢复', busy: true, busyText: '恢复中…'
    }, { default: () => '将覆盖数据', progress: () => '60%' }))
    expect(html).toContain('将覆盖数据')
    expect(html).toContain('60%')
    expect(html).toContain('恢复中…')
    expect(html.match(/<button[^>]*disabled/g)).toHaveLength(2)
  })
})
