<script setup lang="ts">
const mode = defineModel<'manual' | 'auto'>({ required: true })
</script>

<template>
  <div class="review-mode-group">
    <label class="review-mode-option" :class="{ active: mode === 'manual' }">
      <input type="radio" value="manual" v-model="mode" />
      <span class="review-mode-body">
        <span class="review-mode-title">人工审核加入</span>
        <span class="review-mode-desc">用户提交申请后，由比赛负责人、指导老师或管理员审核</span>
      </span>
    </label>
    <label class="review-mode-option" :class="{ active: mode === 'auto' }">
      <input type="radio" value="auto" v-model="mode" />
      <span class="review-mode-body">
        <span class="review-mode-title">自动审核加入</span>
        <span class="review-mode-desc">用户提交申请后立即加入比赛，审核人记为管理员</span>
      </span>
    </label>
  </div>
</template>

<style scoped>
.review-mode-group {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.75rem;
}

.review-mode-option {
  display: flex;
  align-items: flex-start;
  gap: 0.6rem;
  padding: 0.75rem 0.9rem;
  border: 1px solid #ddd;
  border-radius: 8px;
  background: #fff;
  cursor: pointer;
  transition: border-color 0.2s, background 0.2s, box-shadow 0.2s;
}

.review-mode-option:hover {
  border-color: #a5b4fc;
}

.review-mode-option.active {
  border-color: #667eea;
  background: #f5f6ff;
  box-shadow: 0 0 0 2px rgba(102, 126, 234, 0.12);
}

.review-mode-option input[type='radio'] {
  margin-top: 0.15rem;
  padding: 0;
  width: 1rem;
  height: 1rem;
  flex: none;
  accent-color: #667eea;
}

.review-mode-body {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}

.review-mode-title {
  font-size: 0.9rem;
  font-weight: 600;
  color: #333;
}

.review-mode-desc {
  font-size: 0.78rem;
  line-height: 1.4;
  color: #888;
  font-weight: 400;
}

@media (max-width: 640px) {
  .review-mode-group { grid-template-columns: 1fr; }
}
</style>
