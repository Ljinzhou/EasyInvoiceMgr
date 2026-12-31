<script setup lang="ts">
import { onMounted, ref } from 'vue'

const props = withDefaults(defineProps<{
  title?: string
  confirmText?: string
  busyText?: string
  busy?: boolean
}>(), { title: '确认删除', confirmText: '确认删除', busyText: '删除中…' })

const emit = defineEmits<{ cancel: [], confirm: [] }>()
const dialog = ref<HTMLDialogElement>()
onMounted(() => dialog.value?.showModal())
function cancel() {
  if (!props.busy) emit('cancel')
}
</script>

<template>
  <dialog ref="dialog" :aria-label="title" :aria-busy="busy" @cancel.prevent="cancel" @click.self="cancel">
    <section>
      <h2>{{ title }}</h2>
      <div class="message"><slot /></div>
      <slot name="progress" />
      <footer>
        <button autofocus type="button" :disabled="busy" @click="cancel">取消</button>
        <button type="button" class="danger" :disabled="busy" @click="emit('confirm')">
          {{ busy ? busyText : confirmText }}
        </button>
      </footer>
    </section>
  </dialog>
</template>

<style scoped>
dialog { padding: 0; border: none; border-radius: 16px; width: min(420px, calc(100vw - 32px)); max-height: calc(100dvh - 36px); color: #1e293b; box-shadow: 0 18px 50px #0f172a30; margin: auto; }
dialog::backdrop { background: #0f172a80; }
section { padding: 24px; }
h2 { margin: 0 0 12px; font-size: 19px; }
.message { line-height: 1.7; color: #475569; overflow-wrap: anywhere; font-size: 14px; margin-bottom: 22px; }
.message :slotted(strong) { color: #b91c1c; }
footer { display: flex; gap: 10px; justify-content: flex-end; }
button { padding: 10px 20px; border: 0; border-radius: 8px; background: #f1f5f9; color: #334155; font: inherit; cursor: pointer; min-height: 44px; }
button.danger { color: #fff; background: #c53030; }
button:disabled { opacity: .65; cursor: wait; }
</style>
