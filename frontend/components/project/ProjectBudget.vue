<script setup lang="ts">
import { computed } from 'vue'
import { budgetUsagePercent, formatMoney, getEventRemaining } from '../../utils/projectBudget'
import type { EventItem } from '~/stores/eventStore'

const props = defineProps<{ event: EventItem, compact?: boolean }>()
const remaining = computed(() => getEventRemaining(props.event))
const usage = computed(() => budgetUsagePercent(props.event))
const remainingPercent = computed(() => 100 - usage.value)
</script>

<template>
  <div class="budget-overview">
    <div class="budget-item total">
      <span class="b-label">总预算</span>
      <span class="b-value">¥ {{ formatMoney(event.total_budget) }}</span>
    </div>
    <div class="budget-item spent">
      <span class="b-label">已用金额</span>
      <span class="b-value">¥ {{ formatMoney(event.spent_amount) }}</span>
      <div v-if="!compact" class="mini-progress">
        <div class="mini-fill spent-fill" :style="{ width: usage + '%' }"></div>
      </div>
    </div>
    <div v-if="!compact" class="budget-item invoice">
      <span class="b-label">发票总额</span>
      <span class="b-value">¥ {{ formatMoney(event.invoice_total_amount) }}</span>
    </div>
    <div v-if="!compact" class="budget-item reimbursed">
      <span class="b-label">已报销</span>
      <span class="b-value">¥ {{ formatMoney(event.reimbursed_amount) }}</span>
    </div>
    <div class="budget-item remaining" :class="{ 'low': remainingPercent < 20 }">
      <span class="b-label">剩余预算</span>
      <span class="b-value">¥ {{ formatMoney(remaining) }}</span>
      <div v-if="!compact" class="mini-progress">
        <div class="mini-fill" :style="{ width: remainingPercent + '%' }"></div>
      </div>
    </div>
    <div class="budget-item count">
      <span class="b-label">记录数</span>
      <span class="b-value">{{ event.voucher_count ?? 0 }} 条</span>
    </div>
  </div>
</template>

<style scoped>
.budget-overview {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: 10px;
  margin-bottom: 1.2rem;
  padding: 14px;
  background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
  border-radius: 10px;
  border: 1px solid #dee2e6;
}

.budget-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 10px 8px;
  background: white;
  border-radius: 6px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.04);
}

.b-label {
  font-size: 11px;
  color: #7f8c8d;
  margin-bottom: 4px;
}

.b-value {
  font-size: 16px;
  font-weight: 700;
  color: #2c3e50;
}

.budget-item.total .b-value { color: #3498db; }
.budget-item.spent .b-value { color: #e74c3c; }
.budget-item.invoice .b-value { color: #f39c12; }
.budget-item.reimbursed .b-value { color: #27ae60; }
.budget-item.remaining .b-value { color: #9b59b6; }
.budget-item.remaining.low .b-value { color: #e74c3c; }
.budget-item.count .b-value { color: #1abc9c; }

.mini-progress {
  width: 100%;
  height: 3px;
  background: #ecf0f1;
  border-radius: 2px;
  margin-top: 5px;
  overflow: hidden;
}

.mini-fill {
  height: 100%;
  background: linear-gradient(90deg, #9b59b6, #8e44ad);
  border-radius: 2px;
  transition: width 0.4s ease;
}

.mini-fill.spent-fill {
  background: linear-gradient(90deg, #e74c3c, #f39c12);
}

.b-value { overflow-wrap: anywhere; max-width: 100%; }
@media (max-width: 768px) {
  .budget-overview { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 480px) {
  .budget-overview { gap: 8px; padding: 10px; }
  .budget-item { padding: 8px 6px; }
  .b-value { font-size: 14px; }
}
</style>
