<script setup lang="ts">
import type { InvoiceDraft } from '../../utils/invoiceDrafts'
import { computed, ref } from 'vue'
import { invoiceSummary } from '../../utils/invoiceDrafts'

const props = defineProps<{
  items: (InvoiceDraft & { uid: string })[]
  selected: number
  busy: boolean
}>()
const emit = defineEmits<{
  select: [index: number]
  remove: [index: number]
  replace: [file: File, index: number]
  change: [index: number, patch: Partial<InvoiceDraft>]
  parse: [index: number]
}>()
const replacement = ref<HTMLInputElement>()
function chooseReplacement() {
  const input = replacement.value
  const file = input?.files?.[0]
  if (input) input.value = ''
  if (file && !props.busy) emit('replace', file, props.selected)
}
const current = computed(() => props.items[props.selected])
const summary = computed(() => invoiceSummary(props.items))
const fields = [
  { key: 'amount', label: '价税合计（元）', type: 'number', max: 9999999999.99 },
  { key: 'invoice_number', label: '发票号码', type: 'text' },
  { key: 'invoice_date', label: '开票日期', type: 'date' },
  { key: 'invoice_tax_number', label: '销售方税号', type: 'text' },
  { key: 'invoice_type', label: '发票类型', type: 'text' },
  { key: 'item_name', label: '商品名称', type: 'text' }
] as const
function edit(key: keyof InvoiceDraft, event: Event) {
  const value = (event.target as HTMLInputElement).value
  emit('change', props.selected, { [key]: value, parse_status: 'manual', parse_error: '' })
}
</script>

<template>
  <section v-if="current" class="invoice-editor" aria-label="逐张编辑发票">
    <header>
      <b>发票明细 · {{ items.length }} 张</b>
      <span v-if="summary.total !== null">合计 ¥{{ summary.total.toFixed(2) }}</span>
      <span v-else class="warning">请补全第 {{ summary.invalid + 1 }} 张金额</span>
    </header>
    <div class="choices">
      <button v-for="(item, index) in items" :key="item.uid" type="button"
        :aria-pressed="selected === index" :title="item.original_filename" @click="emit('select', index)">
        <span>{{ index + 1 }}. {{ item.invoice_number || item.original_filename }}</span>
        <strong>{{ Number(item.amount) > 0 ? '¥' + Number(item.amount).toFixed(2) : '待填写' }}</strong>
      </button>
    </div>
    <div class="actions">
      <b>第 {{ selected + 1 }} 张</b>
      <small>{{ current.parse_status === 'manual' ? '手动填写' : current.parse_status === 'parsed' ? '已解析' : current.parse_status === 'parsing' ? '解析中…' : '' }}</small>
      <button type="button" :disabled="busy" @click="emit('parse', selected)">重新解析</button>
      <input ref="replacement" hidden type="file" accept=".pdf,.png,.jpg,.jpeg" :disabled="busy" @change="chooseReplacement" />
      <button type="button" :disabled="busy" @click="replacement?.click()">更换文件</button>
      <button class="danger" type="button" :disabled="busy" @click="emit('remove', selected)">移除此张</button>
    </div>
    <p v-if="current.parse_error" class="warning">{{ current.parse_error }}，可手动填写。</p>
    <fieldset :key="current.uid" :disabled="busy">
      <label v-for="field in fields" :key="field.key">
        {{ field.label }}
        <input :type="field.type" :value="current[field.key] ?? ''" :name="field.key"
          :step="field.type === 'number' ? '0.01' : undefined" :min="field.type === 'number' ? '0.01' : undefined"
          :max="field.type === 'number' ? field.max : undefined"
          :maxlength="field.key === 'item_name' ? 200 : 50" :required="field.type === 'number'"
          :placeholder="field.type === 'number' ? '必填' : '选填'" @input="edit(field.key, $event)" />
      </label>
    </fieldset>
  </section>
</template>

<style scoped>
.invoice-editor { display: grid; gap: 12px; min-width: 0; margin-top: 12px; font-size: 13px; color: #334155; }
header, .actions, .choices button { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; }
header, .choices button { justify-content: space-between; }
header span, strong { color: #92400e; font-variant-numeric: tabular-nums; }
.choices { display: grid; gap: 5px; max-height: 180px; overflow: auto; }
button { font: inherit; border: 1px solid #dbe3ef; background: white; color: #334155; padding: 8px 10px; border-radius: 8px; cursor: pointer; }
button:disabled { opacity: .55; cursor: wait; }
.choices button { flex-wrap: nowrap; min-width: 0; text-align: left; }
.choices button span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.choices button[aria-pressed=true] { background: #fffbeb; border-color: #d97706; }
.actions small { flex: 1; color: #64748b; }
.warning, .danger { color: #b42318; margin: 0; overflow-wrap: anywhere; }
fieldset { display: grid; gap: 12px; grid-template-columns: repeat(auto-fit, minmax(min(180px, 100%), 1fr)); min-width: 0; margin: 0; border: 0; padding: 0; }
label { display: grid; gap: 5px; min-width: 0; }
input { font: inherit; padding: 10px; min-width: 0; border: 1px solid #cbd5e1; border-radius: 8px; color: #0f172a; }
input:focus { outline: 2px solid #6366f1; outline-offset: 1px; }
</style>
