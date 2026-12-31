import { computed, onScopeDispose, ref, watch } from 'vue'

function emptyFilters() {
  return {
    startDate: '', endDate: '',
    minAmount: null as number | null | '',
    maxAmount: null as number | null | '',
    uploader: '', invoiceStatus: '', reimburseStatus: ''
  }
}

export function usePurchaseFilters() {
  const filters = ref(emptyFilters())
  const applied = ref(emptyFilters())
  const filterCollapsed = ref(true)
  const sortBy = ref('default')
  const sortAsc = ref(false)
  const showPersonalOnly = ref(false)
  const searchQuery = ref('')
  const name = ref('')
  let timer: ReturnType<typeof setTimeout> | undefined

  watch(searchQuery, value => {
    clearTimeout(timer)
    timer = setTimeout(() => { name.value = value.trim() }, 250)
  })
  onScopeDispose(() => clearTimeout(timer))

  function applyFilters() {
    applied.value = { ...filters.value }
    name.value = searchQuery.value.trim()
  }

  function resetFilters() {
    filters.value = emptyFilters()
    searchQuery.value = ''
    showPersonalOnly.value = false
    applyFilters()
  }

  const filterParams = computed(() => {
    const f = applied.value
    return {
      start_date: f.startDate || undefined,
      end_date: f.endDate || undefined,
      min_amount: f.minAmount === '' ? undefined : f.minAmount ?? undefined,
      max_amount: f.maxAmount === '' ? undefined : f.maxAmount ?? undefined,
      uploader: f.uploader.trim() || undefined,
      invoice_status: f.invoiceStatus || undefined,
      reimburse_status: f.reimburseStatus || undefined,
      q: name.value || undefined,
      sort: sortBy.value,
      order: sortAsc.value ? 'asc' : 'desc'
    }
  })

  const isFiltered = computed(() => Object.entries(filterParams.value).some(
    ([key, value]) => key !== 'sort' && key !== 'order' && value !== undefined
  ))

  return { filters, isFiltered, filterCollapsed, sortBy, sortAsc, showPersonalOnly, searchQuery,
    filterParams, applyFilters, resetFilters }
}
