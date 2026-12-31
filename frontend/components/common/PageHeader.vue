<script setup lang="ts">
defineProps<{ title: string, subtitle?: string, back?: boolean }>()
const emit = defineEmits<{ back: [] }>()
</script>

<template>
  <header class="page-header">
    <button v-if="back" type="button" @click="emit('back')">← 返回</button>
    <div class="heading">
      <h1>{{ title }}</h1>
      <p v-if="subtitle">{{ subtitle }}</p>
    </div>
    <slot />
  </header>
</template>

<style scoped>
.page-header { display: flex; align-items: center; flex-wrap: wrap; gap: 1rem; margin-bottom: 1.5rem; }
.heading { flex: 1 1 200px; min-width: 0; overflow-wrap: anywhere; }
h1 { font-size: 1.85rem; color: #2c3e50; margin: 0; }
button + .heading h1 { font-size: 1.6rem; }
p { margin: .4rem 0 0; color: #64748b; font-size: .9rem; }
button { padding: 9px 16px; color: #334155; background: #f1f5f9; border: 1px solid #cbd5e1; border-radius: 8px; cursor: pointer; }
button:hover { border-color: #667eea; color: #4338ca; }
@media (max-width: 768px) {
  .page-header { flex-direction: column; align-items: stretch; gap: .75rem; }
  .heading { flex: auto; }
  button { min-height: 44px; align-self: flex-start; }
  h1, button + .heading h1 { font-size: 1.35rem; }
}
</style>
