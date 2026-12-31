<script setup lang="ts">
import { ref } from 'vue'

interface Tile {
  uid: string
  is_pdf: boolean
  preview_url?: string
  file_url?: string
  original_filename?: string
  parse_status?: string
}

const props = defineProps<{
  items: Tile[]
  invoice?: boolean
  selected?: number
  busy: boolean
  progress: number
  imageUrl: (path: string) => string
}>()
const emit = defineEmits<{ add: [files: File[]], open: [index: number], remove: [index: number] }>()
const input = ref<HTMLInputElement>()
const dragging = ref(false)
const statuses: Record<string, string> = {
  manual: '手动填写', parsing: '解析中', parsed: '已解析', failed: '解析失败'
}

function add(files?: FileList | null) {
  dragging.value = false
  if (files?.length && !props.busy) emit('add', Array.from(files))
  if (input.value) input.value.value = ''
}
</script>

<template>
  <div class="picker" :class="{ invoice, 'drag-over': dragging }" :aria-busy="busy"
    @dragover.prevent="dragging = !busy" @dragleave="dragging = false" @drop.prevent="add($event.dataTransfer?.files)">
    <input ref="input" type="file" multiple hidden :disabled="busy"
      :accept="invoice ? '.pdf,.png,.jpg,.jpeg' : '.png,.jpg,.jpeg'" @change="add(input?.files)" />
    <button v-if="!items.length" type="button" class="upload-placeholder" :disabled="busy" @click="input?.click()">
      <span class="upload-icon-circle" :class="{ amber: invoice }">
        <svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
      </span>
      <span class="upload-main-text">点击或拖拽上传{{ invoice ? '发票文件' : '购物凭证图片' }}</span>
      <span class="upload-hint">支持 {{ invoice ? 'PDF、' : '' }}JPG、PNG 格式，可一次选择多份</span>
    </button>
    <div v-else class="file-grid">
      <div v-for="(item, index) in items" :key="item.uid" class="file-grid-item" :class="{ selected: index === selected }">
        <button type="button" class="file-grid-thumb" :class="{ 'file-grid-doc': item.is_pdf }"
          :aria-label="'查看' + (item.original_filename || '附件 ' + (index + 1))" @click="emit('open', index)">
          <template v-if="item.is_pdf">
            <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
            <span>PDF</span>
          </template>
          <img v-else :src="imageUrl(item.preview_url || item.file_url || '')" loading="lazy" decoding="async" alt="" />
        </button>
        <span v-if="item.parse_status" class="file-grid-status" :class="'is-' + item.parse_status">
          {{ statuses[item.parse_status] || '待解析' }}
        </span>
        <span class="file-grid-name" :title="item.original_filename">{{ item.original_filename || '附件' }}</span>
        <button type="button" class="file-grid-remove" title="移除" :disabled="busy"
          :aria-label="'移除' + (item.original_filename || '附件 ' + (index + 1))" @click="emit('remove', index)">×</button>
      </div>
      <button type="button" class="file-grid-add" :disabled="busy" @click="input?.click()">
        <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
        <span>添加</span>
      </button>
    </div>
    <progress v-if="busy && progress > 0" aria-label="文件处理进度" :value="progress" max="100" />
  </div>
</template>

<style scoped>
.picker { background: white; padding: .8rem; border: 2px dashed #d1d5db; border-radius: 12px; }
.picker:hover, .drag-over { border-color: #667eea; background: #f8faff; }
.invoice:hover, .invoice.drag-over { border-color: #f59e0b; background: #fffbeb; }
.drag-over { border-style: solid; }
button { font: inherit; padding: 0; background: transparent; border: none; cursor: pointer; }
button:disabled { opacity: .55; cursor: wait; }
progress { width: 100%; height: 5px; margin-top: 8px; }
.upload-placeholder { width: 100%; justify-content: center; min-height: 110px; }
.file-grid-thumb img { width: 100%; height: 100%; object-fit: cover; border-radius: inherit; }
.upload-placeholder { color: #94a3b8; display: flex; flex-direction: column; align-items: center; gap: 8px; }
.upload-icon-circle {
  width: 52px; height: 52px; border-radius: 50%;
  background: linear-gradient(135deg, #eef2ff, #e0e7ff);
  color: #6366f1;
  display: flex; align-items: center; justify-content: center;
}
.upload-icon-circle.amber {
  background: linear-gradient(135deg, #fffbeb, #fef3c7);
  color: #f59e0b;
}
.upload-main-text { font-size: 0.88rem; font-weight: 500; color: #475569; margin: 0; }
.upload-hint { font-size: 0.75rem; color: #94a3b8; margin: 0; }
.file-grid { display: flex; flex-wrap: wrap; gap: .6rem; width: 100%; align-content: flex-start; }
.file-grid-item { position: relative; width: 96px; display: flex; flex-direction: column; gap: 4px; }
.file-grid-thumb {
  width: 96px; height: 96px; object-fit: cover;
  border-radius: 10px; border: 1px solid #e2e8f0; background: #f8fafc; cursor: pointer;
}
.file-grid-doc {
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px;
  color: #b45309; background: #fffbeb; border: 1px dashed #fcd34d; font-size: 11px; font-weight: 600;
}
.file-grid-name { font-size: 11px; color: #64748b; text-align: center; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.file-grid-remove {
  position: absolute; top: -6px; right: -6px; width: 26px; height: 26px; border-radius: 50%;
  background: #ef4444; color: #fff; border: none; display: flex; align-items: center; justify-content: center;
  cursor: pointer; box-shadow: 0 1px 4px rgba(0,0,0,.25); padding: 0;
}
.file-grid-add {
  width: 96px; height: 96px; border-radius: 10px; border: 1.5px dashed #cbd5e1; color: #94a3b8;
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px;
  font-size: 11px; cursor: pointer; transition: all .15s ease; background: #fff;
}
.file-grid-add:hover { border-color: #10b981; color: #10b981; background: #f0fdf4; }
/* 磁贴上的逐张解析状态 */
.file-grid-status {
  position: absolute; left: 4px; top: 4px; z-index: 2;
  padding: 1px 6px; border-radius: 8px;
  font-size: 10px; font-weight: 600; line-height: 1.5;
  color: #fff; background: rgba(100, 116, 139, .92);
  pointer-events: none; white-space: nowrap;
}
.file-grid-status.is-parsed { background: rgba(16, 185, 129, .95); }
.file-grid-status.is-failed { background: rgba(239, 68, 68, .95); }
.file-grid-status.is-parsing { background: rgba(245, 158, 11, .95); }
.file-grid-status.is-pending { background: rgba(148, 163, 184, .95); }
.file-grid-item.selected { outline: 2px solid #d97706; outline-offset: 2px; }
.file-grid-status.is-manual { background: #4f46e5; }
@media (max-width: 480px) {
  .upload-icon-circle { width: 44px; height: 44px; }
  .upload-icon-circle svg { width: 22px; height: 22px; }
  .file-grid { justify-content: center; gap: 14px; }
  .file-grid-remove { width: 32px; height: 32px; }
}
</style>
