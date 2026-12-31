<script setup lang="ts">
import { computed } from 'vue'
import type { EventItem } from '~/stores/eventStore'
import ProjectBudget from './ProjectBudget.vue'

const props = defineProps<{
  event: EventItem
  joined: boolean
  editable: boolean
  pendingCount: number
  joining: boolean
  allowJoin: boolean
}>()
const emit = defineEmits<{
  open: []
  toggle: []
  members: []
  edit: []
  remove: []
  join: []
}>()
const finished = computed(() => props.event.status === 'finished')
const formatDateTime = (date: string | null) => date ? new Date(date).toLocaleString('zh-CN') : '未设置'
</script>

<template>
  <article class="project-card" :class="{ 'finished-project': finished, 'not-joined-project': !joined }">
    <div class="project-header" :class="{ 'finished-project-header': finished, 'not-joined-project-header': !joined }">
      <div class="project-title-section">
        <h3 class="project-title">{{ event.event_name }}</h3>
        <span class="project-status" :class="event.status">{{ finished ? '已结束' : '进行中' }}</span>
        <span v-if="!joined" class="not-member-badge">您未加入该比赛</span>
        <span v-if="!joined && !finished" class="join-mode-hint">
          {{ event.join_review_mode === 'auto' ? '自动审核加入' : '人工审核加入' }}
        </span>
      </div>
      <div class="action-buttons">
        <template v-if="joined">
          <button @click="emit('open')" class="action-btn invoice-btn">📄 购买记录</button>
          <button @click="emit('toggle')" class="action-btn end-btn" :class="{ 'restart-btn': finished }">{{ event.status === 'ongoing' ? '⏹ 结束' : '▶ 重新开启' }}</button>
          <button @click="emit('members')" class="action-btn view-btn">
            📋 人员管理
            <span v-if="pendingCount > 0" class="pending-dot">{{ pendingCount }}</span>
          </button>
          <button v-if="editable" @click="emit('edit')" class="edit-button">
            <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
            编辑
          </button>
          <button v-if="editable" @click="emit('remove')" class="delete-button">
            <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><line x1="10" y1="11" x2="10" y2="17"/><line x1="14" y1="11" x2="14" y2="17"/></svg>
            删除
          </button>
        </template>
        <template v-else>
          <button class="action-btn preview-btn" @click="emit('open')">👁 预览</button>
          <button v-if="!finished && event.join_request_status === 'pending'" class="action-btn join-pending-btn" disabled>
            ⏳ 审核中
          </button>
          <button v-else-if="!finished && allowJoin" class="action-btn join-request-btn" :disabled="joining" @click="emit('join')">
            {{ joining ? '提交中…' : event.join_request_status === 'rejected' ? '再次申请加入' : '✋ 请求加入' }}
          </button>
        </template>
      </div>
    </div>
    <div class="project-body">
      <ProjectBudget :event="event" :compact="!joined" />
      <div v-if="joined" class="info-grid">
        <div class="info-item">
          <span class="info-label">开始时间</span>
          <span class="info-value">{{ formatDateTime(event.event_start_time) }}</span>
        </div>
        <div class="info-item">
          <span class="info-label">结束时间</span>
          <span class="info-value">{{ formatDateTime(event.event_end_time) }}</span>
        </div>
        <template v-if="!finished">
          <div class="info-item">
            <span class="info-label">上传开始</span>
            <span class="info-value">{{ formatDateTime(event.upload_start_time) }}</span>
          </div>
          <div class="info-item">
            <span class="info-label">上传结束</span>
            <span class="info-value">{{ formatDateTime(event.upload_end_time) }}</span>
          </div>
        </template>
      </div>
      <div v-if="joined && event.description" class="description-section">
        <span class="info-label">描述</span>
        <p class="description-text">{{ event.description }}</p>
      </div>
    </div>
  </article>
</template>

<style scoped>
.project-card {
  background: white;
  border-radius: 10px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
  overflow: hidden;
}

.project-header {
  padding: 1.5rem;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.project-title-section {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.project-title {
  margin: 0;
  font-size: 1.3rem;
  font-weight: 600;
}

.project-status {
  padding: 0.3rem 0.8rem;
  border-radius: 12px;
  font-size: 0.85rem;
  font-weight: 500;
  background: rgba(255, 255, 255, 0.2);
}

.project-status.ongoing {
  background: #27ae60;
}

.project-status.finished {
  background: #95a5a6;
}

.project-status.archived {
  background: #7f8c8d;
}

.not-member-badge {
  padding: 0.2rem 0.6rem;
  background: #fef2f2;
  color: #dc2626;
  border: 1px solid #fecaca;
  border-radius: 6px;
  font-size: 0.75rem;
  font-weight: 600;
  white-space: nowrap;
}
.preview-btn {
  background: rgba(255,255,255,0.15) !important;
  border: 1px solid rgba(255,255,255,0.25) !important;
  color: white !important;
}

/* 加入申请 */
.join-mode-hint {
  padding: 0.2rem 0.6rem;
  background: rgba(255,255,255,0.18);
  color: #fff;
  border: 1px solid rgba(255,255,255,0.3);
  border-radius: 6px;
  font-size: 0.75rem;
  white-space: nowrap;
}
.join-request-btn {
  background: #2563eb !important;
  border: 1px solid #1d4ed8 !important;
  color: #fff !important;
  font-weight: 600;
}
.join-request-btn:hover:not(:disabled) {
  background: #1d4ed8 !important;
}
.join-request-btn:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}
.join-pending-btn {
  background: rgba(255,255,255,0.18) !important;
  border: 1px solid rgba(255,255,255,0.3) !important;
  color: #fff !important;
  cursor: default;
}

/* 待审核加入申请红点（挂在「人员管理」按钮上） */
.pending-dot {
  display: inline-block;
  min-width: 16px;
  height: 16px;
  padding: 0 4px;
  margin-left: 0.35rem;
  border-radius: 8px;
  background: #ef4444;
  color: #fff;
  font-size: 0.68rem;
  font-weight: 600;
  line-height: 16px;
  text-align: center;
  vertical-align: 1px;
}

/* 未加入的比赛卡片 */
.project-card.not-joined-project { opacity: 0.7; }
.project-card.not-joined-project:hover { opacity: 0.85; }
.not-joined-project-header { background: linear-gradient(135deg, #94a3b8 0%, #64748b 100%) !important; }

/* 已结束的比赛卡片 */
.project-card.finished-project {
  opacity: 0.85;
  border: 1px solid #e5e7eb;
}
.project-card.finished-project:hover {
  opacity: 1;
  border-color: #d1d5db;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
}
.finished-project-header {
  background: linear-gradient(135deg, #9ca3af 0%, #6b7280 100%) !important;
}
.project-status.finished {
  background: #6b7280;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.edit-button {
  padding: 0.45rem 0.9rem;
  background: rgba(255, 255, 255, 0.15);
  border: 1px solid rgba(255, 255, 255, 0.25);
  color: white;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s ease;
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 13px;
  font-weight: 500;
  backdrop-filter: blur(4px);
}

.edit-button:hover {
  background: rgba(255, 255, 255, 0.28);
  border-color: rgba(255, 255, 255, 0.4);
  transform: translateY(-1px);
}

.action-buttons {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.delete-button {
  padding: 0.45rem 0.9rem;
  background: rgba(220, 53, 69, 0.75);
  border: 1px solid rgba(220, 53, 69, 0.85);
  color: white;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s ease;
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 13px;
  font-weight: 500;
}

.delete-button:hover {
  background: rgba(220, 53, 69, 1);
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(220, 53, 69, 0.35);
}

.project-body {
  padding: 1.5rem;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1rem;
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}

.info-label {
  font-size: 0.85rem;
  color: #7f8c8d;
}

.info-value {
  font-size: 0.95rem;
  color: #2c3e50;
  font-weight: 500;
}

.description-section {
  margin-top: 1rem;
  padding-top: 1rem;
  border-top: 1px solid #ecf0f1;
}

.description-text {
  margin: 0.5rem 0 0 0;
  color: #2c3e50;
  line-height: 1.6;
}

/* 操作按钮样式 */
.action-btn {
  padding: 0.4rem 0.8rem;
  font-size: 12px;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s ease;
  color: white;
}

.invoice-btn { background: #3498db; }
.invoice-btn:hover { background: #2980b9; }

.end-btn { background: #e67e22; }
.end-btn:hover { background: #d35400; }
.restart-btn { background: #3498db; }
.restart-btn:hover { background: #2980b9; }

.view-btn { background: #1abc9c; }
.view-btn:hover { background: #16a085; }


.project-header { flex-wrap: wrap; gap: 1rem; }
.project-title-section { flex-wrap: wrap; min-width: 0; }
.project-title, .description-text { overflow-wrap: anywhere; }
@media (max-width: 768px) {
  .info-grid {
    grid-template-columns: 1fr 1fr;
  }

  .project-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 1rem;
  }

  .project-title-section {
    flex-wrap: wrap;
  }

  .action-buttons {
    flex-wrap: wrap;
    width: 100%;
  }

  .action-btn {
    flex: 1;
    min-width: calc(50% - 0.5rem);
    min-height: 40px;
    justify-content: center;
    font-size: 13px;
    padding: 0.5rem 0.6rem;
  }

  .edit-button, .delete-button {
    min-height: 40px;
    padding: 0.45rem 0.9rem;
  }
}
@media (max-width: 480px) {
  .project-title { font-size: 1.1rem; }
  .project-status { font-size: 0.75rem; padding: 0.2rem 0.6rem; }
  .info-grid { grid-template-columns: 1fr; }
  .action-btn { min-width: 100%; }
  .not-member-badge { font-size: 0.7rem; padding: 0.15rem 0.45rem; }
  .project-title-section { flex-wrap: wrap; gap: 6px; }
}
</style>
