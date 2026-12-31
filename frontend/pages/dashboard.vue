<template>
  <div class="dashboard">
    <!-- 页头 -->
    <header class="dash-header">
      <div class="header-left">
        <h1 class="page-title">总览面板</h1>
        <span v-if="!loading && hasData" class="last-updated">
          <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
          {{ lastUpdatedText }}
        </span>
        <span v-if="isDataStale && hasData" class="stale-badge">数据已过期</span>
      </div>
      <div class="header-right">
        <select v-if="hasData" v-model="selectedEventId" class="project-selector">
          <option :value="null">全部项目汇总</option>
          <option v-if="ongoingEvents.length > 0" :value="'ongoing'">正在进行的项目</option>
        </select>
        <button class="refresh-btn" :class="{ spinning: loading }" @click="refreshData" :disabled="loading">
          <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2">
            <polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/>
          </svg>
          <span>{{ loading ? '刷新中...' : '刷新' }}</span>
        </button>
      </div>
    </header>

    <!-- 骨架屏加载 -->
    <template v-if="loading && !hasData">
      <div class="stats-grid">
        <div v-for="i in 5" :key="'sk'+i" class="stat-card skeleton">
          <div class="sk-circle"></div>
          <div class="sk-lines">
            <div class="sk-line short"></div>
            <div class="sk-line long"></div>
          </div>
        </div>
      </div>
    </template>

    <!-- 空状态 -->
    <template v-else-if="!loading && !hasData">
      <div class="empty-state">
        <div class="empty-illustration">
          <svg viewBox="0 0 200 120" width="200" height="120">
            <rect x="20" y="30" width="45" height="55" rx="6" fill="#e2e8f0"/>
            <rect x="75" y="15" width="45" height="70" rx="6" fill="#cbd5e1"/>
            <rect x="130" y="40" width="45" height="45" rx="6" fill="#e2e8f0"/>
            <circle cx="42" cy="50" r="8" fill="white" opacity="0.6"/>
            <circle cx="152" cy="58" r="8" fill="white" opacity="0.6"/>
            <path d="M60 85 L75 70 L90 78 L105 62 L120 72 L135 58" stroke="#94a3b8" stroke-width="2.5" fill="none" stroke-linecap="round"/>
          </svg>
        </div>
        <h2>欢迎使用财务管理系统</h2>
        <p>还没有任何项目数据，创建一个项目开始管理你的发票和支出吧。</p>
        <div class="empty-actions">
          <NuxtLink to="/events/create" class="btn-primary">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
            创建第一个项目
          </NuxtLink>
          <NuxtLink to="/purchases" class="btn-secondary">浏览购买记录</NuxtLink>
        </div>
      </div>
    </template>

    <!-- 主内容 -->
    <template v-else>
      <!-- 统计卡片 -->
      <div class="stats-grid">
        <div
          v-for="card in statCards"
          :key="card.key"
          class="stat-card"
          :class="[card.variant]"
          @click="card.link ? navigateTo(card.link) : undefined"
          :style="card.link ? 'cursor:pointer' : ''"
        >
          <div class="stat-icon-box">
            <svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
              <path v-if="card.key==='events'" d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>
              <path v-else-if="card.key==='records'" d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline v-if="card.key==='records'" points="14 2 14 8 20 8"/><line v-if="card.key==='records'" x1="16" y1="13" x2="8" y2="13"/><line v-if="card.key==='records'" x1="16" y1="17" x2="8" y2="17"/><polyline v-if="card.key==='records'" points="10 9 9 9 8 9"/>
              <path v-else-if="card.key==='spending'" d="M12 1v22M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/>
              <path v-else-if="card.key==='invoice'" d="M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1-2-1Z"/>
              <path v-else-if="card.key==='reimburse'" d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline v-if="card.key==='reimburse'" points="22 4 12 14.01 9 11.01"/>
            </svg>
          </div>
          <div class="stat-content">
            <div class="stat-value" :class="{ 'value-sm': card.value.length > 9 }">
              <span v-if="card.prefix">{{ card.prefix }}</span>{{ card.displayValue }}
            </div>
            <div class="stat-label">{{ card.label }}</div>
            <div class="stat-sub" v-if="card.sub">
              <span :class="card.subTrend">{{ card.sub }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 按项目环形卡片 -->
      <div v-if="eventStore.events.length > 0" class="project-donuts-section">
        <!-- 进行中的项目 -->
        <h3 v-if="ongoingEvents.length > 0" class="section-title">进行中的项目</h3>
        <div v-if="ongoingEvents.length > 0" class="donut-cards-grid">
          <ProjectUsageCard
            v-for="ev in ongoingEvents" :key="ev.event_id"
            :ev="ev" :selected="ev.event_id === selectedEventId" @open="openProject(ev.event_id)"
          />
        </div>

        <!-- 已结束的项目（只在全部汇总时显示） -->
        <h3 v-if="finishedEvents.length > 0 && !isOngoingSummary" class="section-title finished-title">已结束的项目</h3>
        <div v-if="finishedEvents.length > 0 && !isOngoingSummary" class="donut-cards-grid finished-donut-grid">
          <ProjectUsageCard
            v-for="ev in finishedEvents" :key="ev.event_id"
            :ev="ev" :selected="ev.event_id === selectedEventId" @open="openProject(ev.event_id)"
          />
        </div>
      </div>


      <!-- 快捷操作 -->
      <div class="quick-actions">
        <NuxtLink to="/purchases" class="action-card">
          <div class="action-icon-ring purple">
            <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 2L3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"/><line x1="3" y1="6" x2="21" y2="6"/><path d="M16 10a4 4 0 0 1-8 0"/></svg>
          </div>
          <span>购买记录</span>
        </NuxtLink>
        <NuxtLink to="/events/create" class="action-card">
          <div class="action-icon-ring green">
            <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
          </div>
          <span>新建项目</span>
        </NuxtLink>
        <NuxtLink v-if="canManageUsers" to="/users" class="action-card">
          <div class="action-icon-ring blue">
            <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
          </div>
          <span>学生管理</span>
        </NuxtLink>
        <NuxtLink v-if="canManageInvitationCodes" to="/invitation-codes" class="action-card">
          <div class="action-icon-ring amber">
            <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="5" width="18" height="14" rx="2"/><line x1="3" y1="10" x2="21" y2="10"/></svg>
          </div>
          <span>邀请码</span>
        </NuxtLink>
      </div>

      <!-- 用户排名区块 -->
      <div v-if="hasData" ref="rankingSectionRef" class="ranking-section">
        <div class="section-card">
          <div class="section-header">
            <h3>🏆 用户消费排名</h3>
            <div class="ranking-controls">
              <select v-model="rankingEventFilter" class="ranking-filter">
                <option :value="'all'">全部项目</option>
                <option v-if="ongoingEvents.length > 0" :value="'ongoing'">进行中项目</option>
                <option v-for="ev in ongoingEvents" :key="ev.event_id" :value="ev.event_id">{{ ev.event_name }}</option>
              </select>
            </div>
          </div>
          <div v-if="rankingLoading" class="ranking-skeleton">
            <div v-for="i in 5" :key="'rk'+i" class="ranking-sk-item">
              <div class="sk-circle-sm"></div>
              <div class="sk-line long"></div>
              <div class="sk-line short"></div>
            </div>
          </div>
          <div v-else-if="rankingData.length === 0" class="ranking-empty">
            <p>暂无消费记录数据</p>
          </div>
          <div v-else class="ranking-list">
            <div v-for="(item, idx) in rankingData" :key="item.user_id" class="ranking-item">
              <span class="rank-number" :class="{ 'top1': idx === 0, 'top2': idx === 1, 'top3': idx === 2 }">
                <template v-if="idx === 0">🥇</template>
                <template v-else-if="idx === 1">🥈</template>
                <template v-else-if="idx === 2">🥉</template>
                <template v-else>{{ idx + 1 }}</template>
              </span>
              <div class="rank-avatar" :class="{ 'gold': idx === 0, 'silver': idx === 1, 'bronze': idx === 2 }">{{ (item.real_name || '?').charAt(0).toUpperCase() }}</div>
              <div class="rank-info">
                <span class="rank-name">{{ item.real_name }}</span>
                <span class="rank-meta">{{ item.record_count }} 条记录</span>
              </div>
              <div class="rank-amount-col">
                <span class="rank-amount">¥{{ fmt(item.total_amount) }}</span>
                <div class="rank-bar-bg">
                  <div class="rank-bar-fill" :style="{ width: maxAmount > 0 ? (item.total_amount / maxAmount * 100) + '%' : '0%' }"></div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { formatMoney as fmt, getEventRemaining } from '~/utils/projectBudget'
import ProjectUsageCard from '~/components/project/ProjectUsageCard.vue'
import { navigateTo } from '#imports'
import { ref, computed, onMounted, watch } from 'vue'
import { useEventStore } from '~/stores/eventStore'

definePageMeta({ layout: 'default' })

const { $api } = useNuxtApp()
const eventStore = useEventStore()
const currentUser = ref<any>(null)
const loading = computed(() => eventStore.loading)
const hasData = computed(() => eventStore.events.length > 0)
const isDataStale = computed(() => eventStore.isStale)

const canManageUsers = computed(() =>
  ['admin', 'teacher', 'student_admin'].includes(currentUser.value?.user_type)
)
const canManageInvitationCodes = computed(() =>
  ['admin', 'teacher', 'student_admin'].includes(currentUser.value?.user_type)
)

// 项目选择器
const selectedEventId = ref<number | null | string>('ongoing')
const selectedEvent = computed(() => {
  if (selectedEventId.value === 'ongoing') {
    // 返回 null 表示显示"正在进行中的项目"汇总
    return null
  }
  if (selectedEventId.value === null) {
    return null
  }
  return eventStore.events.find(e => e.event_id === selectedEventId.value) || null
})
const isOngoingSummary = computed(() => selectedEventId.value === 'ongoing')
const isAllSummary = computed(() => selectedEventId.value === null)
// 总览面板的「进行中的项目」只统计当前用户已加入的比赛，不统计未加入的项目。
// 注意：不要改 eventStore.events / totalStats —— 购买记录页(/purchases)依赖它们展示全量比赛统计。
const isJoinedEvent = (e: any) => e.is_member !== false
const ongoingEvents = computed(() => eventStore.events.filter(e => e.status === 'ongoing' && isJoinedEvent(e)))
const finishedEvents = computed(() => eventStore.events.filter(e => e.status === 'finished'))

// 统计数据
const stats = computed(() => eventStore.fullStats)

const lastUpdatedText = computed(() => {
  if (!eventStore.lastFetchTime) return ''
  return '更新于 ' + new Date(eventStore.lastFetchTime).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
})

// 统计卡片配置 - 单项目或汇总
const statCards = computed(() => {
  if (selectedEvent.value) {
    const ev = selectedEvent.value
    const s: any = {
      totalEvents: 1,
      ongoingEvents: ev.status === 'ongoing' ? 1 : 0,
      totalRecords: (ev.invoice_count || 0) + (ev.purchase_record_count || 0),
      invoiceCount: ev.invoice_count || 0,
      purchaseCount: ev.purchase_record_count || 0,
      totalAmount: Number(ev.spent_amount || 0),
      totalBudget: Number(ev.total_budget || 0),
      invoiceTotal: Number(ev.invoice_total_amount || 0),
      reimbursedAmount: Number(ev.reimbursed_amount || 0),
      remainingBudget: getEventRemaining(ev),
      budgetUsageRate: Number(ev.total_budget || 0) > 0 ? ((Number(ev.spent_amount || 0) / Number(ev.total_budget || 0)) * 100).toFixed(1) : '0.0',
      budgetRemainingRate: Number(ev.total_budget || 0) > 0 ? ((getEventRemaining(ev) / Number(ev.total_budget || 0)) * 100).toFixed(1) : '100.0',
      reimburseRate: Number(ev.invoice_total_amount || 0) > 0 ? ((Number(ev.reimbursed_amount || 0) / Number(ev.invoice_total_amount || 0)) * 100).toFixed(1) : '0.0',
      pendingReimburse: Math.max(0, Number(ev.invoice_total_amount || 0) - Number(ev.reimbursed_amount || 0)),
    }
    return [
      { key: 'events', variant: 'indigo', value: s.totalEvents, label: '选中项目', sub: `${ev.status === 'ongoing' ? '进行中' : '已结束'}`, subTrend: '', link: `/purchases/${ev.event_id}`, prefix: '', displayValue: ev.event_name.length > 10 ? ev.event_name.slice(0, 10) + '…' : ev.event_name },
      { key: 'records', variant: 'emerald', value: s.totalRecords, label: '记录总数', sub: `发票 ${s.invoiceCount} | 购物 ${s.purchaseCount}`, subTrend: '', link: `/purchases/${ev.event_id}`, prefix: '', displayValue: String(s.totalRecords) },
      { key: 'spending', variant: 'amber', value: s.totalAmount, label: '支出金额', sub: `预算使用率 ${s.budgetUsageRate}%`, subTrend: Number(s.budgetUsageRate) > 80 ? 'warn' : '', link: '', prefix: '¥', displayValue: fmt(s.totalAmount) },
      { key: 'invoice', variant: 'sky', value: s.invoiceTotal, label: '发票总额', sub: `待报销 ¥${fmt(s.pendingReimburse)}`, subTrend: '', link: '', prefix: '¥', displayValue: fmt(s.invoiceTotal) },
      { key: 'reimburse', variant: 'violet', value: s.remainingBudget, label: '剩余金额', sub: `剩余率 ${s.budgetRemainingRate}%`, subTrend: Number(s.budgetRemainingRate) < 30 ? 'warn' : Number(s.budgetRemainingRate) > 60 ? 'up' : '', link: '', prefix: '¥', displayValue: fmt(s.remainingBudget) },
    ]
  }

  // 汇总模式
  const s = stats.value
  if (isOngoingSummary.value) {
    // 只统计进行中的项目
    const ongoingTotalBudget = ongoingEvents.value.reduce((sum, e) => sum + Number(e.total_budget || 0), 0)
    const ongoingSpent = ongoingEvents.value.reduce((sum, e) => sum + Number(e.spent_amount || 0), 0)
    const totalRemaining = ongoingTotalBudget - ongoingSpent
    const remainingRate = ongoingTotalBudget > 0 ? ((totalRemaining / ongoingTotalBudget) * 100).toFixed(1) : '100.0'
    const ongoingRecords = ongoingEvents.value.reduce((sum, e) => sum + (e.invoice_count || 0) + (e.purchase_record_count || 0), 0)
    return [
      { key: 'events', variant: 'indigo', value: ongoingEvents.value.length, label: '进行中的项目', sub: `${s.totalEvents} 个项目`, subTrend: '', link: '/projects', prefix: '', displayValue: String(ongoingEvents.value.length) },
      { key: 'records', variant: 'emerald', value: ongoingRecords, label: '记录总数', sub: `发票 ${ongoingEvents.value.reduce((sum, e) => sum + (e.invoice_count || 0), 0)} | 购物 ${ongoingEvents.value.reduce((sum, e) => sum + (e.purchase_record_count || 0), 0)}`, subTrend: '', link: '/purchases', prefix: '', displayValue: String(ongoingRecords) },
      { key: 'spending', variant: 'amber', value: ongoingSpent, label: '总支出金额', sub: `预算使用率 ${ongoingTotalBudget > 0 ? ((ongoingSpent / ongoingTotalBudget) * 100).toFixed(1) : '0.0'}%`, subTrend: Number(ongoingSpent / ongoingTotalBudget * 100) > 80 ? 'warn' : '', link: '', prefix: '¥', displayValue: fmt(ongoingSpent) },
      { key: 'invoice', variant: 'sky', value: ongoingEvents.value.reduce((sum, e) => sum + Number(e.invoice_total_amount || 0), 0), label: '发票总额', sub: `待报销 ¥${fmt(ongoingEvents.value.reduce((sum, e) => sum + Math.max(0, Number(e.invoice_total_amount || 0) - Number(e.reimbursed_amount || 0)), 0))}`, subTrend: '', link: '', prefix: '¥', displayValue: fmt(ongoingEvents.value.reduce((sum, e) => sum + Number(e.invoice_total_amount || 0), 0)) },
      { key: 'reimburse', variant: 'violet', value: totalRemaining, label: '剩余金额', sub: `剩余率 ${remainingRate}%`, subTrend: Number(remainingRate) < 30 ? 'warn' : Number(remainingRate) > 60 ? 'up' : '', link: '', prefix: '¥', displayValue: fmt(totalRemaining) },
    ]
  }

  // 全部项目汇总（包含已结束的）
  const totalRemaining = s.totalBudget - s.totalAmount
  const remainingRate = s.totalBudget > 0 ? ((totalRemaining / s.totalBudget) * 100).toFixed(1) : '100.0'
  return [
    { key: 'events', variant: 'indigo', value: s.totalEvents, label: '项目总数', sub: `${s.ongoingEvents} 个进行中 | ${s.totalEvents - s.ongoingEvents} 个已结束`, subTrend: '', link: '/projects', prefix: '', displayValue: String(s.totalEvents) },
    { key: 'records', variant: 'emerald', value: s.totalRecords, label: '记录总数', sub: `发票 ${s.invoiceCount} | 购物 ${s.purchaseCount}`, subTrend: '', link: '/purchases', prefix: '', displayValue: String(s.totalRecords) },
    { key: 'spending', variant: 'amber', value: s.totalAmount, label: '总支出金额', sub: `预算使用率 ${s.budgetUsageRate}%`, subTrend: Number(s.budgetUsageRate) > 80 ? 'warn' : '', link: '', prefix: '¥', displayValue: fmt(s.totalAmount) },
    { key: 'invoice', variant: 'sky', value: s.invoiceTotal, label: '发票总额', sub: `待报销 ¥${fmt(s.pendingReimburse)}`, subTrend: '', link: '', prefix: '¥', displayValue: fmt(s.invoiceTotal) },
    { key: 'reimburse', variant: 'violet', value: totalRemaining, label: '剩余金额', sub: `剩余率 ${remainingRate}%`, subTrend: Number(remainingRate) < 30 ? 'warn' : Number(remainingRate) > 60 ? 'up' : '', link: '', prefix: '¥', displayValue: fmt(totalRemaining) },
  ]
})

// 辅助函数
function openProject(id: number) {
  selectedEventId.value = id
  navigateTo('/purchases/' + id)
}

// 排名
const rankingEventFilter = ref<number | string | null>('ongoing')
const rankingData = ref<any[]>([])
const rankingLoading = ref(false)
const rankingVisible = ref(false)
const rankingSectionRef = ref<HTMLElement | null>(null)

const maxAmount = computed(() => {
  if (rankingData.value.length === 0) return 1
  return Math.max(...rankingData.value.map(r => r.total_amount || 0))
})

async function fetchRanking() {
  rankingLoading.value = true
  try {
    const token = localStorage.getItem('token')
    const params: any = {}
    // 'all' 表示全部项目，'ongoing' 表示进行中项目，数字表示单个项目
    if (rankingEventFilter.value === 'ongoing') {
      params.status = 'ongoing'
    } else if (rankingEventFilter.value && rankingEventFilter.value !== 'all') {
      params.event_id = rankingEventFilter.value
    }
    const resp = await $api.get('/events/stats/user-summary', {
      params,
      headers: { Authorization: `Bearer ${token}` }
    })
    if (resp.data.code === 200) {
      rankingData.value = resp.data.data.rankings || []
    }
  } catch (e) {
    console.error('Failed to fetch ranking:', e)
  } finally {
    rankingLoading.value = false
  }
}

watch(rankingEventFilter, () => {
  if (rankingVisible.value) fetchRanking()
})

async function refreshData() {
  await eventStore.invalidateAndRefresh({ pageSize: 100 })
}

onMounted(async () => {
  const token = localStorage.getItem('token')
  if (!token) { navigateTo('/login'); return }
  const userStr = localStorage.getItem('user')
  currentUser.value = userStr ? JSON.parse(userStr) : null
  await eventStore.ensureLoaded()

  // 可见时懒加载排名
  const observer = new IntersectionObserver((entries) => {
    if (entries[0].isIntersecting) {
      rankingVisible.value = true
      fetchRanking()
      observer.disconnect()
    }
  }, { rootMargin: '200px' })
  if (rankingSectionRef.value) observer.observe(rankingSectionRef.value)
})
</script>

<style scoped>
/* ===== 设计变量 ===== */
.dashboard {
  --dash-bg: #f2f4f7;
  --card-bg: #ffffff;
  --text-1: #0f172a;
  --text-2: #475569;
  --text-3: #94a3b8;
  --border: #e8ecf1;
  --shadow-card: 0 1px 3px rgba(0,0,0,0.04), 0 1px 2px rgba(0,0,0,0.03);
  --shadow-hover: 0 8px 25px rgba(0,0,0,0.08);
  --radius: 14px;
  --radius-sm: 10px;
  max-width: 1320px;
  margin: 0 auto;
}

/* ===== 页头 ===== */
.dash-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1.75rem;
  flex-wrap: wrap;
  gap: 0.75rem;
}
.header-left { display: flex; align-items: center; gap: 1rem; flex-wrap: wrap; }
.header-right { display: flex; align-items: center; gap: 0.75rem; flex-wrap: wrap; }
.project-selector {
  padding: 8px 12px;
  border: 1px solid var(--border);
  border-radius: 8px;
  font-size: 0.85rem;
  color: var(--text-1);
  background: var(--card-bg);
  cursor: pointer;
  min-height: 44px;
  max-width: 240px;
  outline: none;
  transition: border-color 0.2s;
}
.project-selector:focus { border-color: #6366f1; }
.page-title {
  font-size: 1.65rem;
  font-weight: 700;
  color: var(--text-1);
  margin: 0;
  letter-spacing: -0.02em;
}
.last-updated {
  display: flex; align-items: center; gap: 5px;
  font-size: 0.78rem; color: var(--text-3);
}
.stale-badge {
  font-size: 0.72rem;
  background: #fef3c7; color: #92400e;
  padding: 2px 8px; border-radius: 10px; font-weight: 500;
}
.refresh-btn {
  display: flex; align-items: center; gap: 6px;
  padding: 8px 16px;
  background: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: 8px;
  font-size: 0.85rem; color: var(--text-2);
  cursor: pointer;
  transition: all 0.2s;
  font-weight: 500;
}
.refresh-btn:hover { background: #f8fafc; border-color: #cbd5e1; }
.refresh-btn:disabled { opacity: 0.5; cursor: not-allowed; }
.refresh-btn.spinning svg { animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

/* ===== 骨架屏 ===== */
.skeleton {
  animation: shim 1.6s ease-in-out infinite;
  background: linear-gradient(90deg, #f1f5f9 25%, #e2e8f0 50%, #f1f5f9 75%);
  background-size: 200% 100%;
  pointer-events: none;
}
@keyframes shim { 0% { background-position: 200% 0; } 100% { background-position: -200% 0; } }
.stat-card.skeleton {
  display: flex; align-items: center; gap: 1rem; padding: 1.5rem;
  border-radius: var(--radius); min-height: 90px;
}
.sk-circle { width: 44px; height: 44px; border-radius: 50%; background: #e2e8f0; flex-shrink: 0; }
.sk-lines { flex: 1; display: flex; flex-direction: column; gap: 8px; }
.sk-line { height: 12px; background: #e2e8f0; border-radius: 4px; }
.sk-line.short { width: 45%; }
.sk-line.long { width: 75%; }

/* ===== 空状态 ===== */
.empty-state {
  text-align: center; padding: 4rem 2rem;
  background: var(--card-bg); border-radius: var(--radius);
  box-shadow: var(--shadow-card);
}
.empty-illustration { margin-bottom: 1.5rem; }
.empty-state h2 { font-size: 1.4rem; color: var(--text-1); margin: 0 0 0.5rem; }
.empty-state p { color: var(--text-2); margin: 0 0 2rem; font-size: 0.95rem; }
.empty-actions { display: flex; justify-content: center; gap: 1rem; flex-wrap: wrap; }
.btn-primary, .btn-secondary {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 10px 22px; border-radius: 8px;
  font-size: 0.9rem; font-weight: 600; text-decoration: none;
  transition: all 0.2s;
}
.btn-primary { background: linear-gradient(135deg, #6366f1, #8b5cf6); color: white; }
.btn-primary:hover { transform: translateY(-1px); box-shadow: 0 4px 15px rgba(99,102,241,0.35); }
.btn-secondary { background: #f1f5f9; color: var(--text-2); border: 1px solid var(--border); }
.btn-secondary:hover { background: #e2e8f0; }

/* ===== 统计卡片 ===== */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 1rem;
  margin-bottom: 1.25rem;
}
.stat-card {
  background: var(--card-bg);
  border-radius: var(--radius);
  padding: 1.35rem 1.25rem;
  display: flex; align-items: center; gap: 1rem;
  box-shadow: var(--shadow-card);
  border: 1px solid var(--border);
  transition: all 0.25s cubic-bezier(0.4,0,0.2,1);
  position: relative; overflow: hidden;
}
.stat-card::before {
  content: ''; position: absolute;
  top: 0; left: 0; width: 100%; height: 3px;
  opacity: 0; transition: opacity 0.25s;
}
.stat-card.indigo::before { background: #6366f1; }
.stat-card.emerald::before { background: #10b981; }
.stat-card.amber::before  { background: #f59e0b; }
.stat-card.sky::before    { background: #3b82f6; }
.stat-card.violet::before { background: #8b5cf6; }
.stat-card:hover {
  transform: translateY(-4px);
  box-shadow: var(--shadow-hover);
}
.stat-card:hover::before { opacity: 1; }
.stat-icon-box {
  width: 44px; height: 44px; border-radius: 12px;
  display: flex; align-items: center; justify-content: center;
  flex-shrink: 0;
}
.stat-card.indigo .stat-icon-box { background: #eef2ff; color: #6366f1; }
.stat-card.emerald .stat-icon-box { background: #ecfdf5; color: #10b981; }
.stat-card.amber .stat-icon-box  { background: #fffbeb; color: #f59e0b; }
.stat-card.sky .stat-icon-box    { background: #eff6ff; color: #3b82f6; }
.stat-card.violet .stat-icon-box { background: #f5f3ff; color: #8b5cf6; }

.stat-content { min-width: 0; }
.stat-value {
  font-size: 1.55rem; font-weight: 700; color: var(--text-1);
  letter-spacing: -0.02em; line-height: 1.2;
}
.stat-value.value-sm { font-size: 1.2rem; }
.stat-label { font-size: 0.82rem; color: var(--text-2); margin-top: 2px; }
.stat-sub { font-size: 0.73rem; color: var(--text-3); margin-top: 4px; }
.stat-sub .warn { color: #ef4444; }
.stat-sub .up { color: #10b981; }

/* ===== 环形图 ===== */

.section-card {
  background: var(--card-bg);
  border-radius: var(--radius);
  padding: 1.25rem;
  box-shadow: var(--shadow-card);
  border: 1px solid var(--border);
}
.section-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; }
.section-header h3 { font-size: 0.95rem; font-weight: 600; color: var(--text-1); margin: 0; }

/* ===== 快捷操作 ===== */
.quick-actions {
  display: flex; gap: 0.75rem; flex-wrap: wrap;
}
.action-card {
  display: flex; align-items: center; gap: 10px;
  padding: 12px 20px;
  background: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  text-decoration: none; font-size: 0.85rem; font-weight: 500; color: var(--text-2);
  transition: all 0.2s;
  box-shadow: var(--shadow-card);
}
.action-card:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-hover);
  border-color: #cbd5e1;
}
.action-icon-ring {
  width: 36px; height: 36px; border-radius: 10px;
  display: flex; align-items: center; justify-content: center;
}
.action-icon-ring.purple { background: #eef2ff; color: #6366f1; }
.action-icon-ring.green  { background: #ecfdf5; color: #10b981; }
.action-icon-ring.blue   { background: #eff6ff; color: #3b82f6; }
.action-icon-ring.amber  { background: #fffbeb; color: #f59e0b; }

/* ===== 按项目环形卡片 ===== */
.project-donuts-section {
  margin-bottom: 1.25rem;
}
.section-title {
  font-size: 0.95rem;
  font-weight: 600;
  color: var(--text-1);
  margin: 0 0 0.75rem;
}
.section-title.finished-title {
  margin-top: 1.5rem;
  color: #6b7280;
}
.finished-donut-grid {
  opacity: 0.85;
}
.donut-cards-grid {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}


/* ===== 排名区块 ===== */
.ranking-section {
  margin-bottom: 1.25rem;
}
.ranking-controls {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}
.ranking-filter {
  padding: 6px 10px;
  border: 1px solid var(--border);
  border-radius: 6px;
  font-size: 0.8rem;
  color: var(--text-1);
  background: var(--card-bg);
  cursor: pointer;
  min-height: 36px;
  outline: none;
}
.ranking-filter:focus { border-color: #6366f1; }

.ranking-skeleton {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  padding: 0.5rem 0;
}
.ranking-sk-item {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.6rem 0.5rem;
}
.sk-circle-sm {
  width: 32px; height: 32px;
  border-radius: 50%;
  background: #e2e8f0;
  flex-shrink: 0;
}
.ranking-empty {
  text-align: center;
  padding: 2rem;
  color: var(--text-3);
  font-size: 0.85rem;
}
.ranking-list {
  display: flex;
  flex-direction: column;
}
.ranking-item {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.7rem 0.6rem;
  border-bottom: 1px solid #f8fafc;
  transition: background 0.2s;
  border-radius: 8px;
}
.ranking-item:last-child { border-bottom: none; }
.ranking-item:hover { background: #fafbfd; }
.rank-number {
  width: 28px;
  text-align: center;
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--text-3);
  flex-shrink: 0;
}
.rank-number.top1, .rank-number.top2, .rank-number.top3 {
  font-size: 1.1rem;
}
.rank-avatar {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  background: #f1f5f9;
  color: var(--text-2);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 0.85rem;
  flex-shrink: 0;
}
.rank-avatar.gold { background: linear-gradient(135deg, #fef3c7, #fde68a); color: #92400e; }
.rank-avatar.silver { background: linear-gradient(135deg, #f1f5f9, #e2e8f0); color: #475569; }
.rank-avatar.bronze { background: linear-gradient(135deg, #fef2f2, #fed7aa); color: #9a3412; }
.rank-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.rank-name {
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--text-1);
}
.rank-meta {
  font-size: 0.72rem;
  color: var(--text-3);
}
.rank-amount-col {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 4px;
  min-width: 100px;
}
.rank-amount {
  font-size: 0.88rem;
  font-weight: 700;
  color: #6366f1;
}
.rank-bar-bg {
  width: 80px;
  height: 4px;
  background: #f1f5f9;
  border-radius: 2px;
  overflow: hidden;
}
.rank-bar-fill {
  height: 100%;
  border-radius: 2px;
  background: linear-gradient(90deg, #6366f1, #8b5cf6);
  transition: width 0.6s ease;
}

/* ===== 响应式 ===== */
@media (max-width: 768px) {
  .dash-header { flex-direction: column; align-items: flex-start; gap: 0.75rem; }
  .header-right { width: 100%; }
  .project-selector { max-width: none; flex: 1; }
  .refresh-btn { align-self: stretch; justify-content: center; min-height: 44px; }
  .stats-grid { grid-template-columns: repeat(2, 1fr); }
  .stat-value { font-size: 1.3rem; }
  .quick-actions { gap: 0.5rem; }
  .action-card { flex: 1; min-width: calc(50% - 0.5rem); justify-content: center; min-height: 44px; }
  .ranking-controls { flex-wrap: wrap; }
  .rank-amount-col { min-width: 80px; }
  .rank-bar-bg { width: 60px; }
}

@media (max-width: 480px) {
  .page-title { font-size: 1.3rem; }
  .stats-grid { grid-template-columns: 1fr; }
  .stat-card { padding: 1rem; }
  .empty-actions { flex-direction: column; }
  .empty-state { padding: 2.5rem 1.5rem; }
  .empty-state h2 { font-size: 1.15rem; }
  .action-card { min-width: 100%; }
  .ranking-item { flex-wrap: wrap; gap: 0.5rem; }
  .ranking-item > * { min-width: 0; }
  .rank-amount-col { min-width: 100%; flex-direction: row; align-items: center; gap: 8px; }
  .rank-bar-bg { flex: 1; }
  .rank-name, .ranking-item .rank-user { overflow-wrap: anywhere; }
  .header-right { flex-direction: column; align-items: stretch; }
  .project-selector { max-width: none; width: 100%; }
}
</style>
