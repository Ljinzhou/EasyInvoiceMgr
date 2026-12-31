import type { EventItem } from '../stores/eventStore'

type Budget = Pick<EventItem, 'total_budget' | 'spent_amount'>

export function getEventRemaining(event: Budget) {
  return Number(event.total_budget || 0) - Number(event.spent_amount || 0)
}

export function budgetUsagePercent(event: Budget) {
  const budget = Number(event.total_budget || 0)
  const spent = Number(event.spent_amount || 0)
  if (budget <= 0) return spent > 0 ? 100 : 0
  return Math.min(100, Math.max(0, spent / budget * 100))
}

export function formatMoney(value: number | string) {
  return Number(value || 0).toFixed(2)
}
