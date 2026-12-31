<script setup lang="ts">
defineProps<{
  filtered: boolean
  stats: {
    total_amount: number
    invoice_total: number
    pending_reimburse: number
    remaining_budget: number
    total_count: number
  }
}>()

const formatMoney = (amount: number) => amount.toFixed(2)
</script>

<template>
  <div class="stats-panel">
    <div class="stat-card total">
      <span class="stat-label">{{ filtered ? '筛选结果支出' : '总支出' }}</span>
      <span class="stat-value">¥ {{ formatMoney(stats.total_amount) }}</span>
    </div>
    <div class="stat-card invoice">
      <span class="stat-label">发票总额</span>
      <span class="stat-value">¥ {{ formatMoney(stats.invoice_total) }}</span>
    </div>
    <div class="stat-card pending">
      <span class="stat-label">待报销</span>
      <span class="stat-value">¥ {{ formatMoney(stats.pending_reimburse) }}</span>
    </div>
    <div class="stat-card remaining" :class="{ over: stats.remaining_budget < 0 }">
      <span class="stat-label">{{ stats.remaining_budget < 0 ? '项目超支' : '项目余额（预算减支出）' }}</span>
      <span class="stat-value">¥ {{ formatMoney(Math.abs(stats.remaining_budget)) }}</span>
    </div>
    <div class="stat-card count">
      <span class="stat-label">记录数</span>
      <span class="stat-value">{{ stats.total_count }}</span>
    </div>
  </div>
</template>

<style scoped>
.stats-panel {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 12px;
  margin-bottom: 1.5rem;
}

.stat-card {
  background: white;
  padding: 16px;
  border-radius: 10px;
  box-shadow: 0 2px 10px rgba(0,0,0,0.05);
  border-left: 4px solid #3498db;
  text-align: center;
}
.stat-card.total { border-left-color: #667eea; }
.stat-card.invoice { border-left-color: #f39c12; }
.stat-card.pending { border-left-color: #e74c3c; }
.stat-card.count { border-left-color: #95a5a6; }
.stat-card.remaining { border-left-color: #27ae60; }

.stat-label { display: block; font-size: 12px; color: #7f8c8d; margin-bottom: 4px; }
.stat-value { display: block; font-size: 20px; font-weight: 700; color: #2c3e50; }
.stat-card.over { border-left-color: #c0392b; }
.stat-card.over .stat-value { color: #b42318; }

@media (max-width: 768px) {
  .stats-panel { grid-template-columns: repeat(2, 1fr); gap: 10px; }
}
@media (max-width: 480px) {
  .stats-panel { grid-template-columns: 1fr; gap: 8px; }
  .stat-card { padding: 12px; }
  .stat-value { font-size: 18px; }
}
</style>
