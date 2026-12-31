<template>
  <AuthCard register>
    <form @submit.prevent="handleRegister" class="register-form">
      <!-- 区块：基本信息 -->
      <div class="form-section">
        <div class="section-header">
          <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>
          </svg>
          <span>基础信息</span>
        </div>

        <div class="field">
          <label class="field-label">用户名 <em class="req">*</em></label>
          <div class="input-shell">
            <svg class="input-icon" viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
            <input v-model="form.username" type="text" placeholder="请输入用户名" required minlength="3" maxlength="50" />
          </div>
        </div>

        <div class="form-row">
          <div class="field">
            <label class="field-label">密码 <em class="req">*</em></label>
            <div class="input-shell">
              <svg class="input-icon" viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
              <input v-model="form.password" type="password" autocomplete="new-password" placeholder="至少6位" required minlength="6" />
            </div>
          </div>
          <div class="field">
            <label class="field-label">确认密码 <em class="req">*</em></label>
            <div class="input-shell">
              <svg class="input-icon" viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
              <input v-model="form.confirmPassword" type="password" autocomplete="new-password" placeholder="再次输入密码" required />
            </div>
            <Transition name="err-slide">
              <span v-if="passwordError" class="field-error">{{ passwordError }}</span>
            </Transition>
          </div>
        </div>

        <div class="form-row">
          <div class="field">
            <label class="field-label">真实姓名 <em class="req">*</em></label>
            <div class="input-shell">
              <svg class="input-icon" viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg>
              <input v-model="form.real_name" type="text" placeholder="请输入真实姓名" required />
            </div>
          </div>
          <div class="field">
            <label class="field-label">邮箱</label>
            <div class="input-shell">
              <svg class="input-icon" viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/></svg>
              <input v-model="form.email" type="email" placeholder="选填" />
            </div>
          </div>
        </div>

        <div class="form-row">
          <div class="field">
            <label class="field-label">手机号</label>
            <div class="input-shell">
              <svg class="input-icon" viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><rect x="5" y="2" width="14" height="20" rx="2"/><line x1="12" y1="18" x2="12.01" y2="18"/></svg>
              <input v-model="form.phone" type="tel" placeholder="选填" />
            </div>
          </div>
          <div class="field">
            <label class="field-label">学号/工号</label>
            <div class="input-shell">
              <svg class="input-icon" viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><rect x="2" y="5" width="20" height="14" rx="2"/><path d="M2 10h20"/></svg>
              <input v-model="form.student_or_staff_id" type="text" placeholder="选填" />
            </div>
          </div>
        </div>
      </div>

      <!-- 区块：邀请码 -->
      <div class="form-section invite-section">
        <div class="section-header">
          <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <rect x="2" y="5" width="20" height="14" rx="2"/><line x1="2" y1="10" x2="22" y2="10"/>
          </svg>
          <span>邀请码</span>
          <span class="optional-tag">可选</span>
        </div>

        <div class="invite-info">
          <p class="invite-info-text">填写邀请码可获取更高权限：</p>
          <div class="invite-roles">
            <span class="role-chip student">学生</span>
            <span class="role-chip student-admin">学生管理员</span>
            <span class="role-chip teacher">老师</span>
            <span class="role-chip admin">管理员</span>
          </div>
        </div>

        <div class="field">
          <label class="field-label">邀请码</label>
          <div class="invite-input-row">
            <div class="input-shell invite-input">
              <svg class="input-icon" viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="m21 2-2 2m-7.61 7.61a5.5 5.5 0 1 1-7.78 7.78 5.5 5.5 0 0 1 7.78-7.78Zm0 0L15.5 7.5m0 0 3 3L22 7l-3-3m-3.5 3.5L19 4"/></svg>
              <input v-model="form.invitation_code" type="text" placeholder="如有请输入，留空则注册为学生" @blur="verifyInvitationCode" />
            </div>
            <Transition name="fade">
              <button v-if="form.invitation_code && !codeVerified" type="button" @click="verifyInvitationCode" class="btn-verify" :disabled="verifyingCode">
                <span v-if="verifyingCode" class="btn-spinner-sm"></span>
                {{ verifyingCode ? '验证中' : '验证' }}
              </button>
            </Transition>
          </div>

          <Transition name="err-slide">
            <div v-if="codeVerifyResult" class="verify-result" :class="codeVerifyResult.valid ? 'success' : 'error'">
              <span>{{ codeVerifyResult.message }}</span>
              <span v-if="codeVerifyResult.valid" class="target-badge">{{ getTypeText(codeVerifyResult.target_user_type) }}</span>
            </div>
          </Transition>
        </div>

        <Transition name="err-slide">
          <div v-if="detectedType" class="detected-type">
            <span class="detected-label">注册后将获得</span>
            <span class="detected-value">{{ getTypeText(detectedType) }}</span>
            <span class="detected-label">权限</span>
          </div>
        </Transition>
      </div>

      <AuthSubmit :busy="registering" :disabled="!!passwordError" label="立即注册" busy-text="注册中..." />
    </form>
  </AuthCard>
</template>

<script setup>
import AuthCard from '~/components/auth/AuthCard.vue'
import AuthSubmit from '~/components/auth/AuthSubmit.vue'
import { ref, computed } from 'vue'

definePageMeta({ layout: false })

const { $api } = useNuxtApp()

const form = ref({
  username: '',
  password: '',
  confirmPassword: '',
  real_name: '',
  email: '',
  phone: '',
  student_or_staff_id: '',
  invitation_code: ''
})

const registering = ref(false)
const verifyingCode = ref(false)
const passwordError = computed(() => form.value.confirmPassword && form.value.password !== form.value.confirmPassword
  ? '两次输入的密码不一致' : '')
const codeVerifyResult = ref(null)
const codeVerified = ref(false)

const detectedType = computed(() => {
  if (codeVerifyResult.value?.valid) {
    return codeVerifyResult.value.target_user_type
  }
  return form.value.invitation_code ? null : 'student'
})

const verifyInvitationCode = async () => {
  const code = form.value.invitation_code?.trim()

  if (!code) {
    codeVerifyResult.value = null
    codeVerified.value = false
    return
  }

  verifyingCode.value = true

  try {
    const response = await $api.post('/invitation-codes/verify', { code })

    if (response.data.code === 200) {
      const data = response.data.data
      codeVerifyResult.value = {
        valid: data.valid,
        message: data.valid ? '邀请码有效！' : `${data.reason || '邀请码无效'}`,
        target_user_type: data.valid ? data.target_user_type : null
      }
      codeVerified.value = data.valid
    } else {
      codeVerifyResult.value = {
        valid: false,
        message: response.data.message || '验证失败',
        target_user_type: null
      }
      codeVerified.value = false
    }
  } catch (error) {
    codeVerifyResult.value = {
      valid: false,
      message: '验证请求失败，请稍后重试',
      target_user_type: null
    }
    codeVerified.value = false
  } finally {
    verifyingCode.value = false
  }
}

const getTypeText = (type) => {
  const map = {
    admin: '管理员',
    teacher: '老师',
    student_admin: '学生管理员',
    student: '学生'
  }
  return map[type] || type
}

const handleRegister = async () => {
  if (passwordError.value || registering.value) return
  registering.value = true

  try {
    let user_type = 'student'

    if (form.value.invitation_code?.trim() && codeVerifyResult.value?.valid) {
      user_type = codeVerifyResult.value.target_user_type
    }

    const payload = {
      username: form.value.username,
      password: form.value.password,
      real_name: form.value.real_name,
      email: form.value.email || null,
      phone: form.value.phone || null,
      student_or_staff_id: form.value.student_or_staff_id || null,
      user_type: user_type,
      invitation_code: form.value.invitation_code?.trim() || null
    }

    const response = await $api.post('/auth/register', payload)

    if (response.data.code === 200) {
      alert('注册成功！正在跳转到登录页...')
      navigateTo('/login')
    } else {
      alert('注册失败：' + (response.data.message || '未知错误'))
    }
  } catch (error) {
    const msg = error.response?.data?.message || error.message || '注册失败，请稍后重试'
    alert('注册失败：' + msg)
  } finally {
    registering.value = false
  }
}
</script>

<style scoped>
.register-form {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

/* --- 区块 --- */
.form-section {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.section-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding-bottom: 10px;
  border-bottom: 1.5px solid rgba(148, 163, 184, 0.12);
  font-size: 0.88rem;
  font-weight: 600;
  color: #334155;
}

.section-header svg {
  color: #667eea;
  flex-shrink: 0;
}

.optional-tag {
  font-size: 0.7rem;
  font-weight: 600;
  background: rgba(102, 126, 234, 0.1);
  color: #667eea;
  padding: 2px 8px;
  border-radius: 8px;
  margin-left: auto;
}

/* --- 表单项 --- */
.field {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.field-label {
  font-size: 0.8rem;
  font-weight: 600;
  color: #475569;
}

.req {
  color: #ef4444;
  font-style: normal;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

/* --- 输入框容器 --- */
.input-shell {
  position: relative;
  display: flex;
  align-items: center;
}

.input-icon {
  position: absolute;
  left: 14px;
  color: #94a3b8;
  pointer-events: none;
  transition: color 0.25s;
  flex-shrink: 0;
}

.input-shell input {
  width: 100%;
  padding: 12px 14px 12px 42px;
  font-size: 0.9rem;
  color: #1e293b;
  background: rgba(255, 255, 255, 0.6);
  border: 1.5px solid rgba(148, 163, 184, 0.25);
  border-radius: 12px;
  outline: none;
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  box-sizing: border-box;
}

.input-shell input::placeholder {
  color: #b0b8c8;
}

.input-shell input:focus {
  border-color: #667eea;
  background: rgba(255, 255, 255, 0.85);
  box-shadow: 0 0 0 4px rgba(102, 126, 234, 0.1);
}

.input-shell:focus-within .input-icon {
  color: #667eea;
}

/* --- 表单项错误 --- */
.field-error {
  display: block;
  font-size: 0.78rem;
  color: #dc2626;
  font-weight: 500;
  padding-left: 2px;
}

.err-slide-enter-active {
  transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
}
.err-slide-leave-active {
  transition: all 0.2s ease-in;
}
.err-slide-enter-from {
  opacity: 0;
  transform: translateY(-6px);
}
.err-slide-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}

/* --- 邀请码区块 --- */
.invite-section {
  background: rgba(102, 126, 234, 0.04);
  border: 1.5px solid rgba(102, 126, 234, 0.1);
  border-radius: 16px;
  padding: 20px;
}

.invite-info {
  background: rgba(255, 255, 255, 0.6);
  border-radius: 10px;
  padding: 12px 16px;
  border-left: 3px solid #667eea;
}

.invite-info-text {
  margin: 0 0 10px;
  font-size: 0.82rem;
  color: #475569;
  font-weight: 500;
}

.invite-roles {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.role-chip {
  display: inline-flex;
  align-items: center;
  padding: 3px 10px;
  border-radius: 8px;
  font-size: 0.72rem;
  font-weight: 600;
}

.role-chip.student { background: rgba(34, 197, 94, 0.1); color: #16a34a; }
.role-chip.student-admin { background: rgba(139, 92, 246, 0.1); color: #7c3aed; }
.role-chip.teacher { background: rgba(59, 130, 246, 0.1); color: #2563eb; }
.role-chip.admin { background: rgba(239, 68, 68, 0.1); color: #dc2626; }

.invite-input-row {
  display: flex;
  gap: 10px;
}

.invite-input {
  flex: 1;
}

.btn-verify {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 0 20px;
  height: auto;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 12px;
  cursor: pointer;
  font-weight: 600;
  font-size: 0.85rem;
  white-space: nowrap;
  transition: all 0.25s ease;
  flex-shrink: 0;
}

.btn-verify:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.35);
}

.btn-verify:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.btn-spinner-sm {
  width: 14px;
  height: 14px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top-color: #fff;
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
}

/* --- 验证结果 --- */
.verify-result {
  margin-top: 10px;
  padding: 10px 14px;
  border-radius: 10px;
  font-size: 0.82rem;
  font-weight: 500;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
}

.verify-result.success {
  background: rgba(34, 197, 94, 0.08);
  color: #16a34a;
  border: 1px solid rgba(34, 197, 94, 0.15);
}

.verify-result.error {
  background: rgba(239, 68, 68, 0.08);
  color: #dc2626;
  border: 1px solid rgba(239, 68, 68, 0.15);
}

.target-badge {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 3px 12px;
  border-radius: 8px;
  font-size: 0.72rem;
  font-weight: 700;
}

/* --- 检测到的类型 --- */
.detected-type {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 10px 14px;
  background: rgba(102, 126, 234, 0.06);
  border: 1px dashed rgba(102, 126, 234, 0.2);
  border-radius: 10px;
  font-size: 0.82rem;
}

.detected-label { color: #94a3b8; }
.detected-value { font-weight: 700; color: #667eea; }

@keyframes spin { to { transform: rotate(360deg); } }

/* 过渡动画 */
.fade-enter-active, .fade-leave-active { transition: opacity 0.15s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }

@media (max-width: 768px) {
  .form-row {
    grid-template-columns: 1fr;
    gap: 16px;
  }
}
@media (max-width: 480px) {
  .input-shell input {
    min-height: 48px;
    padding: 12px 12px 12px 40px;
    font-size: 16px; /* 防止 iOS 缩放 */
    border-radius: 10px;
  }

  .input-icon { left: 12px; }

  .section-header { font-size: 0.82rem; }

  .invite-section { padding: 16px; }
  .invite-info { padding: 10px 14px; }

  .invite-input-row {
    flex-direction: column;
    gap: 10px;
  }

  .btn-verify {
    width: 100%;
    min-height: 44px;
    justify-content: center;
    padding: 12px 20px;
  }

  .verify-result {
    padding: 8px 12px;
    font-size: 0.78rem;
  }

  .detected-type {
    padding: 8px 12px;
    font-size: 0.78rem;
  }
}
@media (max-width: 375px) {
  .role-chip {
    font-size: 0.68rem;
    padding: 2px 8px;
  }
}
</style>
