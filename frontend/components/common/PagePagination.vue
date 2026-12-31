<script setup lang="ts">
const props = defineProps<{
  page: number
  pages: number
  total: number
  pageSize?: number
}>()
const emit = defineEmits<{ change: [page: number, size?: number] }>()
function go(page: number) {
  if (page > 0 && page <= props.pages && page !== props.page) emit('change', page, props.pageSize)
}
function resize(event: Event) {
  emit('change', 1, Number((event.target as HTMLSelectElement).value))
}
</script>

<template>
  <nav v-if="total > 0" aria-label="分页">
    <label v-if="pageSize">
      每页
      <select aria-label="每页条数" :value="pageSize" @change="resize">
        <option v-for="n in [10, 20, 30, 50, 100]" :key="n" :value="n">{{ n }}</option>
      </select>
      条，共 {{ total }} 条
    </label>
    <span v-else>共 {{ total }} 条</span>
    <div>
      <button type="button" :disabled="page <= 1" @click="go(1)">首页</button>
      <button type="button" :disabled="page <= 1" @click="go(page - 1)">上一页</button>
      <span aria-live="polite">{{ page }} / {{ pages }}</span>
      <button type="button" :disabled="page >= pages" @click="go(page + 1)">下一页</button>
      <button type="button" :disabled="page >= pages" @click="go(pages)">末页</button>
    </div>
  </nav>
</template>

<style scoped>
nav, div, label { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
nav { justify-content: space-between; padding: 16px 0; font-size: 14px; color: #475569; }
span { font-variant-numeric: tabular-nums; }
button, select { font: inherit; color: #334155; background: white; border: 1px solid #cbd5e1; padding: 7px 12px; border-radius: 7px; cursor: pointer; }
button:disabled { opacity: .48; cursor: default; }
button:hover:enabled { color: #4338ca; border-color: #6366f1; }
@media (max-width: 640px) {
  nav, div { justify-content: center; gap: 6px; font-size: 13px; }
  div { width: 100%; }
  button, select { min-height: 44px; padding-inline: 6px; }
}
</style>
