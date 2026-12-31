<template>
  <AuthCard>
    <form @submit.prevent="handleLogin" class="login-form">
      <div class="field">
        <label for="username" class="field-label">用户名</label>
        <div class="input-shell">
          <svg class="input-icon" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
            <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
            <circle cx="12" cy="7" r="4"/>
          </svg>
          <input
            id="username"
            v-model="form.username"
            type="text"
            required
            placeholder="请输入用户名"
            autocomplete="username"
          />
        </div>
      </div>

      <div class="field">
        <label for="password" class="field-label">密码</label>
        <div class="input-shell">
          <svg class="input-icon" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
            <rect x="3" y="11" width="18" height="11" rx="2" ry="2"/>
            <path d="M7 11V7a5 5 0 0 1 10 0v4"/>
          </svg>
          <input
            id="password"
            v-model="form.password"
            type="password"
            required
            placeholder="请输入密码"
            autocomplete="current-password"
          />
        </div>
      </div>

      <!-- 错误提示 -->
      <Transition name="error-pop">
        <div v-if="error" class="error-banner">
          <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
            <circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>
          </svg>
          <span>{{ error }}</span>
        </div>
      </Transition>

      <AuthSubmit :busy="loading" label="登 录" busy-text="登录中..." />
    </form>
  </AuthCard>
</template>

<script setup>
import AuthCard from '~/components/auth/AuthCard.vue'
import AuthSubmit from '~/components/auth/AuthSubmit.vue'
import { ref } from 'vue'
import { useUserStore } from '~/stores/userStore'
import { useEventStore } from '~/stores/eventStore'
import { useCacheStore } from '~/stores/cache'

definePageMeta({
  layout: false
})

const { $api } = useNuxtApp()
const userStore = useUserStore()

const form = ref({
  username: '',
  password: ''
})

const loading = ref(false)
const error = ref('')

const handleLogin = async () => {
  loading.value = true
  error.value = ''

  try {
    const response = await $api.post('/auth/login', form.value)

    if (response.data.code === 200) {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      localStorage.removeItem('app_cache')
      userStore.clearUser()
      const eventStore = useEventStore()
      eventStore.$reset()
      const cacheStore = useCacheStore()
      cacheStore.clear()

      localStorage.setItem('token', response.data.data.token)
      userStore.saveToStorage(response.data.data.user)
      navigateTo('/dashboard')
    } else {
      error.value = response.data.message
    }
  } catch (err) {
    console.error('登录失败:', err.message)
    error.value = err.response?.data?.message || '登录失败，请稍后重试'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
/* --- 表单 --- */
.login-form {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

/* --- 表单项 --- */
.field {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.field-label {
  font-size: 0.82rem;
  font-weight: 600;
  color: #475569;
  letter-spacing: 0.02em;
}

.input-shell {
  position: relative;
  display: flex;
  align-items: center;
}

.input-icon {
  position: absolute;
  left: 16px;
  color: #94a3b8;
  pointer-events: none;
  transition: color 0.25s;
}

.input-shell input {
  width: 100%;
  padding: 14px 16px 14px 46px;
  font-size: 0.95rem;
  color: #1e293b;
  background: rgba(255, 255, 255, 0.6);
  border: 1.5px solid rgba(148, 163, 184, 0.25);
  border-radius: 14px;
  outline: none;
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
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

/* --- 错误横幅 --- */
.error-banner {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 16px;
  background: rgba(239, 68, 68, 0.08);
  border: 1px solid rgba(239, 68, 68, 0.15);
  border-radius: 12px;
  color: #dc2626;
  font-size: 0.85rem;
  font-weight: 500;
}

.error-pop-enter-active {
  transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
}
.error-pop-leave-active {
  transition: all 0.2s ease-in;
}
.error-pop-enter-from {
  opacity: 0;
  transform: translateY(-8px) scale(0.96);
}
.error-pop-leave-to {
  opacity: 0;
  transform: scale(0.96);
}

@media (max-width: 480px) {
  .login-form {
    gap: 16px;
  }

  .input-shell input {
    min-height: 48px;
    padding: 13px 14px 13px 44px;
    font-size: 16px; /* 防止 iOS 缩放 */
    border-radius: 12px;
  }

  .input-icon {
    left: 14px;
  }

  .error-banner {
    padding: 10px 14px;
    font-size: 0.82rem;
    border-radius: 10px;
  }
}
</style>
