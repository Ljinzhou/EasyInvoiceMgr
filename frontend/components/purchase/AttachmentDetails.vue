<script setup lang="ts">
import { computed, ref } from 'vue'
import { invoiceSummary } from '../../utils/invoiceDrafts'

interface DetailFile {
  file_id?: number
  file_key?: string
  original_filename?: string
  is_pdf?: boolean
  preview_is_image?: boolean
  preview_url?: string
  file_url?: string
  invoice_number?: string
  invoice_date?: string
  invoice_tax_number?: string
  invoice_type?: string
  invoice_item_name?: string
  invoice_amount?: number | string | null
}

const props = defineProps<{ files: DetailFile[], invoice?: boolean, recordedTotal?: number | string }>()
const emit = defineEmits<{ open: [file: DetailFile] }>()
const failed = ref(new Set<string>())
const summary = computed(() => invoiceSummary(props.files.map(file => ({ amount: file.invoice_amount }))))
const total = computed(() => summary.value.total ?? (Number(props.recordedTotal) || null))
const source = (file: DetailFile) => file.preview_url || file.file_url || ''
</script>

<template>
  <section class="attachments" :class="{ invoices: invoice }">
    <header>
      <h4>{{ invoice ? '发票明细' : '购物凭证' }}（{{ files.length }}）</h4>
      <strong v-if="invoice && total !== null">
        {{ summary.total === null ? '记录合计' : '价税合计' }} ¥{{ total.toFixed(2) }}
      </strong>
    </header>
    <p v-if="invoice && summary.invalid >= 0" class="notice">部分发票缺少金额，请核对原件。</p>
    <p v-if="!files.length">暂无附件</p>
    <div class="files">
      <article v-for="(file, index) in files" :key="file.file_id || file.file_key || index">
        <button type="button" class="detail-file-tile" @click="emit('open', file)"
          :aria-label="(file.is_pdf ? '下载 ' : '查看 ') + (file.original_filename || '附件 ' + (index + 1))">
          <img v-if="source(file) && (!file.is_pdf || file.preview_is_image) && !failed.has(source(file))"
            :src="source(file)" alt="" loading="lazy" @error="failed.add(source(file))" />
          <span v-else class="placeholder">{{ file.is_pdf ? 'PDF' : '无预览' }}</span>
          <span>{{ file.is_pdf ? '下载 PDF' : '查看原图' }}</span>
        </button>
        <div class="info">
          <div class="line">
            <b>{{ index + 1 }}. {{ file.original_filename || (invoice ? '发票' : '凭证') }}</b>
            <strong v-if="invoice">{{ Number(file.invoice_amount) > 0 ? '¥' + Number(file.invoice_amount).toFixed(2) : '金额待核对' }}</strong>
          </div>
          <dl v-if="invoice">
            <dt>发票号码</dt><dd>{{ file.invoice_number || '未填写' }}</dd>
            <dt>开票日期</dt><dd>{{ file.invoice_date || '未填写' }}</dd>
            <template v-if="file.invoice_item_name"><dt>商品名称</dt><dd>{{ file.invoice_item_name }}</dd></template>
            <template v-if="file.invoice_type"><dt>发票类型</dt><dd>{{ file.invoice_type }}</dd></template>
            <template v-if="file.invoice_tax_number"><dt>销售方税号</dt><dd>{{ file.invoice_tax_number }}</dd></template>
          </dl>
        </div>
      </article>
    </div>
  </section>
</template>

<style scoped>
.attachments { font-size: 13px; color: #334155; }
.attachments + .attachments { margin-top: 18px; }
header, .line { display: flex; align-items: baseline; justify-content: space-between; flex-wrap: wrap; gap: 6px; }
h4, p, dd { margin: 0; }
header { padding-bottom: 8px; }
.files { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr)); gap: 10px; }
.invoices .files { grid-template-columns: 1fr; }
article { display: grid; grid-template-columns: 80px minmax(0, 1fr); gap: 14px; align-items: center; border: 1px solid #e2e8f0; padding: 12px; border-radius: 10px; }
button { display: grid; gap: 5px; font-size: 12px; cursor: pointer; color: #4338ca; background: none; border: 0; padding: 0; }
img, .placeholder { width: 100%; height: 72px; object-fit: contain; display: grid; place-items: center; background: #f1f5f9; border-radius: 6px; }
.info { overflow-wrap: anywhere; }
strong, .notice { color: #92400e; font-variant-numeric: tabular-nums; }
.notice { margin-bottom: 8px; }
dl { display: grid; grid-template-columns: max-content 1fr; gap: 4px 10px; margin: 8px 0 0; font-variant-numeric: tabular-nums; }
dt { color: #64748b; }
@media (max-width: 480px) {
  article { grid-template-columns: 66px minmax(0, 1fr); gap: 8px; padding: 8px; align-items: start; }
  dl { grid-template-columns: 1fr; gap: 2px; }
  dd { margin-bottom: 4px; }
}
</style>
