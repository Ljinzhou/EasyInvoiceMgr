import { shallowRef } from 'vue'
import { removeDraft, type InvoiceDraft } from '../utils/invoiceDrafts'

type Draft = InvoiceDraft & { uid: string }
type Change = { item: Draft, index: number, replacementId?: string }

// 撤销时保留旧草稿的预览和手动修改，在保存或放弃编辑后统一释放。
export function useInvoiceChanges(dispose: (drafts: Draft[]) => void) {
  const history = shallowRef<Change[]>([])

  function remove(items: Draft[], index: number, selected: number) {
    const result = removeDraft(items, index, selected)
    history.value = [...history.value, { item: result.removed, index }]
    return result.selected
  }

  function replace(items: Draft[], index: number, replacement: Draft) {
    const [item] = items.splice(index, 1, replacement)
    history.value = [...history.value, { item, index, replacementId: replacement.uid }]
  }

  function undo(items: Draft[]) {
    const last = history.value.at(-1)
    if (!last) return
    history.value = history.value.slice(0, -1)
    const { item, index, replacementId } = last
    if (replacementId) {
      const pos = items.findIndex(row => row.uid === replacementId)
      if (pos >= 0) dispose(items.splice(pos, 1))
    }
    const existing = items.findIndex(row =>
      (row.file_md5 && row.file_md5 === item.file_md5) || (row.file_key && row.file_key === item.file_key))
    if (existing >= 0) {
      dispose([item])
      return existing
    }
    const position = Math.min(index, items.length)
    items.splice(position, 0, item)
    return position
  }

  function clear() {
    dispose(history.value.map(entry => entry.item))
    history.value = []
  }

  return { history, remove, replace, undo, clear }
}
