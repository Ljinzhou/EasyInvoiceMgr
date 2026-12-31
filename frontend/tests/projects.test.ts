import { describe, expect, it } from 'vitest'
import { h } from 'vue'
import { renderToString } from 'vue/server-renderer'
import ProjectCard from '../components/project/ProjectCard.vue'
import type { EventItem } from '../stores/eventStore'
import { budgetUsagePercent, getEventRemaining } from '../utils/projectBudget'

const renderCard = (joined: boolean, changes: Partial<EventItem>) => {
  const event = { event_name: '测试', status: 'ongoing', total_budget: 100, spent_amount: 110,
    invoice_total_amount: 50, voucher_count: 2, ...changes } as EventItem
  return renderToString(h(ProjectCard, {
    event, joined, editable: joined, joining: false, allowJoin: true, pendingCount: 3
  }))
}

describe('项目管理', () => {
  it('已加入的项目显示实际超支金额，进度条限制在 100% 以内', async () => {
    const html = await renderCard(true, {})
    expect(html).toContain('¥ -10.00')
    expect(html).toContain('width:100%')
    expect(html).toContain('人员管理')
    expect(html).toContain('发票总额')
    expect(html).not.toContain('请求加入')
    const zero = { total_budget: 0, spent_amount: 20 }
    expect(budgetUsagePercent(zero)).toBe(100)
    expect(getEventRemaining(zero)).toBe(-20)
  })

  it('未加入的项目只显示精简预算，根据申请状态显示对应按钮', async () => {
    const pending = await renderCard(false, { join_request_status: 'pending' })
    expect(pending).toContain('审核中')
    expect(pending).not.toContain('请求加入')
    expect(pending).not.toContain('人员管理')
    expect(pending).not.toContain('发票总额')
    expect(await renderCard(false, { join_request_status: 'rejected' })).toContain('再次申请加入')
  })

  it('结束的项目对非成员仅提供预览，成员保留管理操作', async () => {
    const guest = await renderCard(false, { status: 'finished' })
    expect(guest).toContain('预览')
    expect(guest).not.toContain('请求加入')
    expect(guest).not.toContain('重新开启')
    expect(await renderCard(true, { status: 'finished' })).toContain('重新开启')
  })
})
