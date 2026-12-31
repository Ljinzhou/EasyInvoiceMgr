<script setup lang="ts">
import { computed } from 'vue'
import type { EventItem } from '~/stores/eventStore'
import { budgetUsagePercent, formatMoney as fmt, getEventRemaining } from '../../utils/projectBudget'

const props = defineProps<{ ev: EventItem, selected: boolean }>()
const emit = defineEmits<{ open: [] }>()
const finished = computed(() => props.ev.status === 'finished')
const usage = computed(() => budgetUsagePercent(props.ev))
const remaining = computed(() => getEventRemaining(props.ev))
const remainingPercent = computed(() => 100 - usage.value)
const tone = computed(() => usage.value > 90 ? 'danger' : usage.value > 70 ? 'warn' : 'ok')
</script>

<template>
  <article class="donut-card" role="link" tabindex="0"
    :class="[finished ? 'finished-donut-card' : 'accent-' + tone, { selected }]"
    @click="emit('open')" @keydown.enter="emit('open')">
    <div class="dc-header">
      <div class="dc-status-dot" :class="ev.status"></div>
      <h4 class="dc-name">{{ ev.event_name }}</h4>
      <span class="dc-member-tag" :class="ev.is_member !== false ? 'joined' : 'not-joined'">{{ ev.is_member !== false ? '已加入' : '未加入' }}</span>
      <span class="dc-leader" v-if="ev.leader_name">{{ ev.leader_name }}</span>
    </div>
    <div class="dc-body">
      <div class="dc-donut">
        <svg viewBox="0 0 100 100" width="100" height="100">
          <circle cx="50" cy="50" r="42" fill="none" stroke="#f1f5f9" stroke-width="8"/>
          <circle
            cx="50" cy="50" r="42" fill="none"
            :stroke="finished ? '#9ca3af' : usage > 90 ? '#ef4444' : 'url(#dg-' + ev.event_id + ')'"
            stroke-width="8"
            stroke-linecap="round"
            :stroke-dasharray="2 * Math.PI * 42"
            :stroke-dashoffset="2 * Math.PI * 42 * (1 - usage / 100)"
            transform="rotate(-90 50 50)"
            class="donut-arc"
          />
          <defs>
            <linearGradient :id="'dg-' + ev.event_id" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stop-color="#6366f1"/>
              <stop offset="100%" stop-color="#8b5cf6"/>
            </linearGradient>
          </defs>
          <text x="50" y="49" text-anchor="middle" font-size="20" font-weight="700" fill="#1e293b">{{ usage.toFixed(1) }}%</text>
          <text x="50" y="66" text-anchor="middle" font-size="8.5" fill="#94a3b8">使用率</text>
        </svg>
      </div>
      <div class="dc-info">
        <div class="dc-amounts">
          <div class="dc-amt">
            <span class="dc-amt-label">已用</span>
            <span class="dc-amt-value spent">¥{{ fmt(ev.spent_amount) }}</span>
          </div>
          <div class="dc-amt">
            <span class="dc-amt-label">总预算</span>
            <span class="dc-amt-value">¥{{ fmt(ev.total_budget) }}</span>
          </div>
          <div class="dc-amt">
            <span class="dc-amt-label">剩余</span>
            <span class="dc-amt-value" :class="tone">¥{{ fmt(remaining) }}</span>
          </div>
          <div class="dc-amt">
            <span class="dc-amt-label">发票总额</span>
            <span class="dc-amt-value invoice">¥{{ fmt(ev.invoice_total_amount) }}</span>
          </div>
        </div>
        <div class="dc-bar-row">
          <span class="dc-bar-label">预算使用</span>
          <div class="dc-bar-track">
            <div class="dc-bar-fill" :class="tone" :style="{ width: usage + '%' }"></div>
          </div>
          <span class="dc-bar-val" :class="tone">¥{{ fmt(ev.spent_amount) }}</span>
        </div>
        <div v-if="!finished" class="dc-bar-row">
          <span class="dc-bar-label">剩余预算</span>
          <div class="dc-bar-track">
            <div class="dc-bar-fill remaining" :style="{ width: remainingPercent + '%' }"></div>
          </div>
          <span class="dc-bar-val remaining-val">¥{{ fmt(remaining) }}</span>
        </div>
        <div class="dc-meta">
          <span class="dc-meta-tag">🧾 {{ ev.invoice_count || 0 }} 发票</span>
          <span class="dc-meta-tag">🛒 {{ ev.purchase_record_count || 0 }} 购物</span>
        </div>
      </div>
    </div>
  </article>
</template>

<style scoped>
.donut-arc { transition: stroke-dashoffset 0.8s cubic-bezier(0.34,1.56,0.64,1); }
.finished-donut-card {
  border-left-color: #9ca3af !important;
  border-color: #e5e7eb;
}
.finished-donut-card:hover {
  opacity: 1;
}
.donut-card.finished-donut-card::after {
  background: radial-gradient(ellipse at 0% 50%, rgba(156,163,175,0.05) 0%, transparent 60%);
}
.dc-status-dot.finished { background: #9ca3af; }
/* 卡片 */
.donut-card {
  position: relative;
  background: var(--card-bg);
  border-radius: var(--radius);
  padding: 1.1rem 1.35rem 1.1rem 1.1rem;
  box-shadow: var(--shadow-card);
  border: 1px solid var(--border);
  border-left: 4px solid #e2e8f0;
  cursor: pointer;
  transition: all 0.25s cubic-bezier(0.4,0,0.2,1);
  overflow: hidden;
}
.donut-card::after {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: var(--radius);
  background: radial-gradient(ellipse at 0% 50%, rgba(99,102,241,0.03) 0%, transparent 60%);
  pointer-events: none;
}
.donut-card:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-hover);
  border-left-width: 5px;
}
.donut-card.selected {
  border-color: #cbd5e1;
  border-left-color: #6366f1;
  box-shadow: 0 0 0 2px rgba(99,102,241,0.10), var(--shadow-card);
}
/* 强调边框颜色 */
.donut-card.accent-ok     { border-left-color: #6366f1; }
.donut-card.accent-warn   { border-left-color: #f59e0b; }
.donut-card.accent-danger { border-left-color: #ef4444; }
.donut-card.accent-ok:hover     { border-left-color: #4f46e5; }
.donut-card.accent-warn:hover   { border-left-color: #d97706; }
.donut-card.accent-danger:hover { border-left-color: #dc2626; }

/* 卡片头部 */
.dc-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 0.7rem;
}
.dc-status-dot {
  width: 8px; height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}
.dc-status-dot.ongoing   { background: #10b981; box-shadow: 0 0 6px rgba(16,185,129,0.4); }
.dc-status-dot.completed { background: #94a3b8; }
.dc-status-dot.archived  { background: #cbd5e1; }
.dc-name {
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--text-1);
  margin: 0;
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.dc-leader {
  font-size: 0.7rem;
  color: var(--text-3);
  background: #f1f5f9;
  padding: 2px 8px;
  border-radius: 4px;
  flex-shrink: 0;
}
.dc-member-tag {
  font-size: 0.65rem;
  font-weight: 600;
  padding: 1px 7px;
  border-radius: 4px;
  flex-shrink: 0;
  white-space: nowrap;
}
.dc-member-tag.joined { background: #dcfce7; color: #16a34a; }
.dc-member-tag.not-joined { background: #fef2f2; color: #dc2626; }

/* 卡片主体 */
.dc-body {
  display: flex;
  align-items: center;
  gap: 1.5rem;
}
.dc-donut {
  flex-shrink: 0;
}
.dc-donut svg {
  display: block;
}
.dc-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

/* 四列金额网格 */
.dc-amounts {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 0.6rem;
}
.dc-amt {
  display: flex;
  flex-direction: column;
  gap: 1px;
}
.dc-amt-label {
  font-size: 0.66rem;
  color: var(--text-3);
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: 0.02em;
}
.dc-amt-value {
  font-size: 0.88rem;
  font-weight: 650;
  color: var(--text-1);
  letter-spacing: -0.01em;
}
.dc-amt-value.spent   { color: #6366f1; }
.dc-amt-value.invoice { color: #3b82f6; }
.dc-amt-value.ok      { color: #059669; }
.dc-amt-value.warn    { color: #d97706; }
.dc-amt-value.danger  { color: #dc2626; }

/* 进度条行 */
.dc-bar-row {
  display: flex;
  align-items: center;
  gap: 8px;
}
.dc-bar-label {
  font-size: 0.7rem;
  color: var(--text-3);
  min-width: 48px;
  font-weight: 500;
}
.dc-bar-track {
  flex: 1;
  height: 5px;
  background: #f1f5f9;
  border-radius: 3px;
  overflow: hidden;
  min-width: 50px;
}
.dc-bar-fill {
  height: 100%;
  border-radius: 3px;
  transition: width 0.7s cubic-bezier(0.34,1.56,0.64,1);
}
.dc-bar-fill.ok     { background: linear-gradient(90deg, #6366f1, #818cf8); }
.dc-bar-fill.warn   { background: linear-gradient(90deg, #f59e0b, #fbbf24); }
.dc-bar-fill.danger { background: linear-gradient(90deg, #ef4444, #f87171); }
.dc-bar-fill.remaining { background: linear-gradient(90deg, #10b981, #34d399); }
.dc-bar-val {
  font-size: 0.75rem;
  font-weight: 700;
  color: var(--text-2);
  min-width: 30px;
  text-align: right;
}
.dc-bar-val.ok     { color: #059669; }
.dc-bar-val.warn   { color: #d97706; }
.dc-bar-val.danger { color: #dc2626; }
.dc-bar-val.remaining-val { color: #10b981; }

/* 元信息标签 */
.dc-meta {
  display: flex;
  gap: 8px;
}
.dc-meta-tag {
  font-size: 0.7rem;
  color: var(--text-3);
  background: #f8fafc;
  padding: 3px 8px;
  border-radius: 5px;
  border: 1px solid #f1f5f9;
}

@media (max-width: 480px) {
  .donut-card { padding: 1rem; border-left-width: 3px; }
  .dc-body { flex-direction: column; align-items: center; }
  .dc-info { width: 100%; }
  .dc-amounts { grid-template-columns: repeat(2, 1fr); gap: 0.5rem; }
  .dc-bar-row { width: 100%; }
  .dc-meta { justify-content: center; }
}
</style>
