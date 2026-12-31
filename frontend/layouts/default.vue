<template>
  <div class="layout-container">
    <!-- 移动端顶部导航栏 -->
    <div class="mobile-topbar">
      <button class="hamburger-btn" @click="toggleMobileMenu" :class="{ active: mobileMenuOpen }">
        <span></span><span></span><span></span>
      </button>
      <h2 class="mobile-title">财务管理系统</h2>
      <button class="mobile-settings-btn" @click="showSettingsModal = true" title="设置">⚙️</button>
    </div>

    <!-- 移动端遮罩层 -->
    <div v-if="mobileMenuOpen" class="mobile-overlay" @click="mobileMenuOpen = false"></div>

    <aside class="sidebar" :class="{ 'mobile-open': mobileMenuOpen }">
      <div class="sidebar-header">
        <h2>财务管理系统</h2>
      </div>
      <nav class="sidebar-nav">
        <NuxtLink to="/dashboard" class="nav-item" :class="{ active: route.path === '/dashboard' }" @click="mobileMenuOpen = false">
          <span class="nav-icon">📊</span>
          <span class="nav-text">总览面板</span>
        </NuxtLink>
        <NuxtLink to="/purchases" class="nav-item" :class="{ active: route.path.startsWith('/purchases') }" @click="mobileMenuOpen = false">
          <span class="nav-icon">🛒</span>
          <span class="nav-text">购买记录</span>
        </NuxtLink>
        <NuxtLink to="/projects" class="nav-item" :class="{ active: route.path.startsWith('/projects') }" @click="mobileMenuOpen = false">
          <span class="nav-icon">📁</span>
          <span class="nav-text">项目管理</span>
          <span
            v-if="eventStore.pendingJoinTotal > 0"
            class="nav-dot"
            :title="`${eventStore.pendingJoinTotal} 条加入申请待审核`"
          >{{ eventStore.pendingJoinTotal > 99 ? '99+' : eventStore.pendingJoinTotal }}</span>
        </NuxtLink>
        <NuxtLink v-if="isMounted && canManageUsers" to="/users" class="nav-item" :class="{ active: route.path.startsWith('/users') }" @click="mobileMenuOpen = false">
          <span class="nav-icon">👥</span>
          <span class="nav-text">学生管理</span>
        </NuxtLink>
        <NuxtLink v-if="isMounted && canManageInvitationCodes" to="/invitation-codes" class="nav-item" :class="{ active: route.path.startsWith('/invitation-codes') }" @click="mobileMenuOpen = false">
          <span class="nav-icon">🎫</span>
          <span class="nav-text">邀请码管理</span>
        </NuxtLink>
        <NuxtLink v-if="isMounted && isAdmin" to="/settings" class="nav-item" :class="{ active: route.path.startsWith('/settings') }" @click="mobileMenuOpen = false">
          <span class="nav-icon">⚙️</span>
          <span class="nav-text">系统设置</span>
        </NuxtLink>
        <NuxtLink v-if="isMounted && isAdmin" to="/operation-logs" class="nav-item" :class="{ active: route.path.startsWith('/operation-logs') }" @click="mobileMenuOpen = false">
          <span class="nav-icon">📋</span>
          <span class="nav-text">操作日志</span>
        </NuxtLink>
      </nav>
      <div class="sidebar-footer">
        <div class="user-info" @click="showSettingsModal = true">
          <div class="user-avatar">
            <template v-if="isMounted && userAvatarUrl && !avatarLoadError">
              <img
                :src="userAvatarUrl"
                class="avatar-image"
                loading="lazy"
                @error="avatarLoadError = true"
                alt=""
              />
            </template>
            <span v-else class="avatar-initial">{{ userInitial }}</span>
          </div>
          <div class="user-details">
            <div class="user-name">{{ isMounted ? userName : '未登录' }}</div>
            <div class="user-role">{{ isMounted ? userRole : '未知' }}</div>
          </div>
          <button class="settings-btn" title="设置">⚙️</button>
        </div>
        <button @click="handleLogout" class="logout-button">退出登录</button>
      </div>
    </aside>
    <main class="main-content">
      <slot />
    </main>

    <div v-if="showSettingsModal" class="modal-overlay" @mousedown.self="showSettingsModal = false">
      <div class="settings-modal">
        <div class="modal-header">
          <h2>⚙️ 个人设置</h2>
          <button @click="showSettingsModal = false" class="close-btn">×</button>
        </div>
        <div class="modal-body">
          <div class="settings-tabs">
            <button
              :class="['tab-btn', { active: activeTab === 'profile' }]"
              @click="activeTab = 'profile'"
            >基本信息</button>
            <button
              :class="['tab-btn', { active: activeTab === 'password' }]"
              @click="activeTab = 'password'"
            >修改密码</button>
            <button
              :class="['tab-btn', { active: activeTab === 'permissions' }]"
              @click="activeTab = 'permissions'"
            >权限说明</button>
          </div>

          <div v-if="activeTab === 'profile'" class="tab-content">
            <div class="profile-avatar-section">
              <AvatarUpload
                :current-avatar-url="userAvatarUrl"
                @avatar-updated="handleAvatarUpdated"
              />
            </div>
            <div class="section-divider"></div>
            <form @submit.prevent="saveSettings" class="settings-form">
              <div class="form-group">
                <label>用户名</label>
                <input v-model="settingsForm.username" type="text" disabled class="disabled-input" />
              </div>
              <div class="form-group">
                <label>真实姓名</label>
                <input v-model="settingsForm.real_name" type="text" required />
              </div>
              <div class="form-group">
                <label>邮箱</label>
                <input v-model="settingsForm.email" type="email" />
              </div>
              <div class="form-group">
                <label>手机号</label>
                <input v-model="settingsForm.phone" type="tel" />
              </div>
              <div class="form-group">
                <label>学号/工号</label>
                <input v-model="settingsForm.student_or_staff_id" type="text" />
              </div>
              <div class="form-group">
                <label>当前角色</label>
                <input :value="userRole" type="text" disabled class="disabled-input" />
              </div>
              <transition name="toast-fade">
                <div v-if="settingsMsg" class="settings-msg" :class="settingsMsgType">{{ settingsMsg }}</div>
              </transition>
              <div class="form-actions">
                <button type="button" @click="showSettingsModal = false" class="cancel-btn">取消</button>
                <button type="submit" class="save-btn" :disabled="saving">{{ saving ? '保存中...' : '保存' }}</button>
              </div>
            </form>
          </div>

          <div v-if="activeTab === 'password'" class="tab-content">
            <div class="password-header">
              <div class="password-icon-ring">
                <svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0110 0v4"/>
                  <circle cx="12" cy="16" r="1"/>
                </svg>
              </div>
              <p class="password-subtitle">请设置一个安全强度高的密码</p>
            </div>
            <form @submit.prevent="changePassword" class="settings-form">
              <div class="form-group">
                <label>旧密码</label>
                <div class="password-input-wrap">
                  <input v-model="passwordForm.old_password" :type="showOldPassword ? 'text' : 'password'" required placeholder="请输入当前密码" />
                  <button type="button" class="toggle-visibility" @click="showOldPassword = !showOldPassword" tabindex="-1">
                    <svg v-if="!showOldPassword" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><path d="M17.94 17.94A10.07 10.07 0 0112 20c-7 0-11-8-11-8a18.45 18.45 0 015.06-5.94M9.9 4.24A9.12 9.12 0 0112 4c7 0 11 8 11 8a18.5 18.5 0 01-2.16 3.19m-6.72-1.07a3 3 0 11-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>
                    <svg v-else viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
                  </button>
                </div>
              </div>
              <div class="form-group">
                <label>新密码</label>
                <div class="password-input-wrap">
                  <input v-model="passwordForm.new_password" :type="showNewPassword ? 'text' : 'password'" required placeholder="请输入新密码（至少8位，含字母和数字）" @input="updatePasswordStrength" />
                  <button type="button" class="toggle-visibility" @click="showNewPassword = !showNewPassword" tabindex="-1">
                    <svg v-if="!showNewPassword" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><path d="M17.94 17.94A10.07 10.07 0 0112 20c-7 0-11-8-11-8a18.45 18.45 0 015.06-5.94M9.9 4.24A9.12 9.12 0 0112 4c7 0 11 8 11 8a18.5 18.5 0 01-2.16 3.19m-6.72-1.07a3 3 0 11-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>
                    <svg v-else viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
                  </button>
                </div>
                <div v-if="passwordForm.new_password" class="strength-meter">
                  <div class="strength-bar">
                    <div class="strength-fill" :class="strengthClass" :style="{ width: strengthPercent + '%' }"></div>
                  </div>
                  <span class="strength-label" :class="strengthClass">{{ strengthLabel }}</span>
                </div>
              </div>
              <div class="form-group">
                <label>确认新密码</label>
                <div class="password-input-wrap">
                  <input v-model="passwordForm.confirm_password" :type="showConfirmPassword ? 'text' : 'password'" required placeholder="请再次输入新密码" />
                  <button type="button" class="toggle-visibility" @click="showConfirmPassword = !showConfirmPassword" tabindex="-1">
                    <svg v-if="!showConfirmPassword" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><path d="M17.94 17.94A10.07 10.07 0 0112 20c-7 0-11-8-11-8a18.45 18.45 0 015.06-5.94M9.9 4.24A9.12 9.12 0 0112 4c7 0 11 8 11 8a18.5 18.5 0 01-2.16 3.19m-6.72-1.07a3 3 0 11-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>
                    <svg v-else viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
                  </button>
                </div>
                <span v-if="passwordForm.confirm_password && passwordForm.new_password !== passwordForm.confirm_password" class="field-hint error">两次输入的密码不一致</span>
                <span v-else-if="passwordForm.confirm_password && passwordForm.new_password === passwordForm.confirm_password" class="field-hint success">密码匹配</span>
              </div>
              <transition name="toast-fade">
                <div v-if="passwordMsg" class="settings-msg" :class="passwordMsgType">{{ passwordMsg }}</div>
              </transition>
              <div class="form-actions">
                <button type="button" @click="activeTab = 'profile'" class="cancel-btn">取消</button>
                <button type="submit" class="save-btn" :disabled="passwordSaving">{{ passwordSaving ? '修改中...' : '修改密码' }}</button>
              </div>
            </form>
          </div>

          <div v-if="activeTab === 'permissions'" class="tab-content">
            <div class="permissions-info">
              <h3>当前权限：{{ userRole }}</h3>
              <p class="permission-desc">{{ permissionDescription }}</p>
            </div>
            <div class="permissions-matrix">
              <h3>权限操作矩阵</h3>
              <table class="matrix-table">
                <thead>
                  <tr>
                    <th>功能模块</th>
                    <th>管理员</th>
                    <th>教师</th>
                    <th>学生管理员</th>
                    <th>学生</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td>查看发票</td>
                    <td class="allowed">✓</td>
                    <td class="allowed">✓</td>
                    <td class="allowed">✓</td>
                    <td class="allowed">✓</td>
                  </tr>
                  <tr>
                    <td>上传发票</td>
                    <td class="allowed">✓</td>
                    <td class="allowed">✓</td>
                    <td class="allowed">✓</td>
                    <td class="allowed">✓</td>
                  </tr>
                  <tr>
                    <td>审核发票</td>
                    <td class="allowed">✓</td>
                    <td class="allowed">✓</td>
                    <td class="allowed">✓</td>
                    <td class="denied">✗</td>
                  </tr>
                  <tr>
                    <td>创建/管理项目</td>
                    <td class="allowed">✓</td>
                    <td class="allowed">✓</td>
                    <td class="allowed">✓</td>
                    <td class="denied">✗</td>
                  </tr>
                  <tr>
                    <td>人员管理</td>
                    <td class="allowed">✓</td>
                    <td class="allowed">✓</td>
                    <td class="allowed">✓</td>
                    <td class="denied">✗</td>
                  </tr>
                  <tr>
                    <td>邀请码管理</td>
                    <td class="allowed">✓</td>
                    <td class="allowed">✓</td>
                    <td class="allowed">✓</td>
                    <td class="denied">✗</td>
                  </tr>
                  <tr>
                    <td>修改用户角色</td>
                    <td class="allowed">✓</td>
                    <td class="denied">✗</td>
                    <td class="denied">✗</td>
                    <td class="denied">✗</td>
                  </tr>
                  <tr>
                    <td>删除用户</td>
                    <td class="allowed">✓</td>
                    <td class="allowed">✓</td>
                    <td class="allowed">✓</td>
                    <td class="denied">✗</td>
                  </tr>
                  <tr>
                    <td>系统设置</td>
                    <td class="allowed">✓</td>
                    <td class="denied">✗</td>
                    <td class="denied">✗</td>
                    <td class="denied">✗</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>

  <!-- 全局操作提示 -->
  <transition name="global-toast-fade">
    <div v-if="globalToast.visible" class="global-toast" :class="globalToast.type">
      <svg v-if="globalToast.type === 'success'" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"/></svg>
      <span>{{ globalToast.message }}</span>
    </div>
  </transition>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { isAxiosError } from 'axios'
import { useUserStore } from '~/stores/userStore'
import { useEventStore } from '~/stores/eventStore'
import { useCacheStore } from '~/stores/cache'

const { $api } = useNuxtApp()
const route = useRoute()
const userStore = useUserStore()
userStore.loadFromStorage()
const eventStore = useEventStore()
const { getUploadUrl } = useUploadUrl()

const isMounted = ref(false)
const showSettingsModal = ref(false)
const activeTab = ref('profile')
const saving = ref(false)
const mobileMenuOpen = ref(false)

onMounted(() => {
  isMounted.value = true
})

// ===== 待审核加入申请红点 =====
// 进入页面拉一次，之后每分钟刷新；切回浏览器标签页时也刷新，
// 保证「有人申请加入」能在导航栏上及时冒红点。
let pendingJoinTimer: ReturnType<typeof setInterval> | null = null

const refreshPendingJoinCounts = () => {
  if (!userStore.userType) return
  eventStore.fetchPendingJoinCounts()
}

const handleVisibilityChange = () => {
  if (document.visibilityState === 'visible') refreshPendingJoinCounts()
}

onMounted(() => {
  refreshPendingJoinCounts()
  pendingJoinTimer = setInterval(refreshPendingJoinCounts, 60 * 1000)
  document.addEventListener('visibilitychange', handleVisibilityChange)
})

// 移动端抽屉打开时锁定背景滚动，避免滑动穿透到下层页面
watch(mobileMenuOpen, (open) => {
  if (typeof document !== 'undefined') {
    document.body.style.overflow = open ? 'hidden' : ''
  }
})

// 按 ESC 关闭移动端抽屉
const handleEscapeKey = (e: KeyboardEvent) => {
  if (e.key === 'Escape' && mobileMenuOpen.value) {
    mobileMenuOpen.value = false
  }
}

onMounted(() => {
  document.addEventListener('keydown', handleEscapeKey)
})

onBeforeUnmount(() => {
  if (pendingJoinTimer) clearInterval(pendingJoinTimer)
  pendingJoinTimer = null
  document.removeEventListener('visibilitychange', handleVisibilityChange)
  document.removeEventListener('keydown', handleEscapeKey)
  document.body.style.overflow = ''
})

const toggleMobileMenu = () => {
  mobileMenuOpen.value = !mobileMenuOpen.value
}

// 路由变化时关闭移动端菜单，并刷新红点（审核完回到列表能立即更新）
watch(() => route.path, () => {
  mobileMenuOpen.value = false
  refreshPendingJoinCounts()
})
const userAvatarUrl = computed(() => getUploadUrl(userStore.avatarUrl))
const avatarLoadError = ref(false)
// 头像 URL 变化时重置加载错误状态
watch(userAvatarUrl, () => {
  avatarLoadError.value = false
})
	const settingsMsg = ref('')
	const settingsMsgType = ref('success')
	const globalToast = reactive({ visible: false, message: '', type: 'success' })
	let globalToastTimer: ReturnType<typeof setTimeout> | null = null

	function showGlobalToast(message: string, type = 'success') {
	  globalToast.visible = true
	  globalToast.message = message
	  globalToast.type = type
	  if (globalToastTimer) clearTimeout(globalToastTimer)
	  globalToastTimer = setTimeout(() => { globalToast.visible = false }, 2500)
	}

const settingsForm = ref({
  username: '',
  real_name: '',
  email: '',
  phone: '',
  student_or_staff_id: ''
})

onMounted(() => {
  const u = userStore.user
  if (u) {
    settingsForm.value = {
      username: u.username || '',
      real_name: u.real_name || '',
      email: u.email || '',
      phone: u.phone || '',
      student_or_staff_id: u.student_or_staff_id || ''
    }
  }
})

const userName = userStore.realName
const userRole = userStore.userRole
const userInitial = computed(() => (userName.value || '?').charAt(0).toUpperCase())

const canManageUsers = computed(() => {
  return ['admin', 'teacher', 'student_admin'].includes(userStore.userType)
})

const canManageInvitationCodes = computed(() => {
  return userStore.userType === 'admin'
})

const isAdmin = computed(() => userStore.userType === 'admin')

const permissionDescription = computed(() => {
  const descriptions: Record<string, string> = {
    admin: '拥有系统最高权限，可管理所有用户、项目和发票，可修改用户角色和系统设置。',
    teacher: '拥有完全管理权限，可审核发票、管理项目和人员，可管理邀请码。',
    student_admin: '可审核发票、创建和管理项目、管理人员和邀请码，协助老师进行数据管理工作。',
    student: '默认权限，仅可查看和上传发票。'
  }
  return descriptions[userStore.userType] || ''
})

function handleAvatarUpdated(newUrl: string) {
  userStore.updateAvatar(newUrl || '')
  avatarLoadError.value = false
  if (newUrl) {
    showSettingsModal.value = false
    showGlobalToast('头像保存成功')
  }
}

const saveSettings = async () => {
  saving.value = true
  try {
    const token = localStorage.getItem('token')
    const response = await $api.put(`/auth/users/${userStore.userId}`, settingsForm.value, {
      headers: { Authorization: `Bearer ${token}` }
    })

    if (response.data.code === 200) {
      userStore.saveToStorage(settingsForm.value)
      settingsMsg.value = '设置保存成功'
      settingsMsgType.value = 'success'
    } else {
      settingsMsg.value = response.data.message || '保存失败'
      settingsMsgType.value = 'error'
    }
  } catch (error) {
    settingsMsg.value = '保存失败，请稍后重试'
    settingsMsgType.value = 'error'
  } finally {
    saving.value = false
  }
}

const passwordForm = ref({
  old_password: '',
  new_password: '',
  confirm_password: ''
})
const showOldPassword = ref(false)
const showNewPassword = ref(false)
const showConfirmPassword = ref(false)
const passwordSaving = ref(false)
const passwordMsg = ref('')
const passwordMsgType = ref('success')
const strengthPercent = ref(0)
const strengthClass = ref('')
const strengthLabel = ref('')

function updatePasswordStrength() {
  const pwd = passwordForm.value.new_password
  if (!pwd) {
    strengthPercent.value = 0
    strengthClass.value = ''
    strengthLabel.value = ''
    return
  }
  let score = 0
  if (pwd.length >= 8) score++
  if (pwd.length >= 12) score++
  if (/[a-z]/.test(pwd) && /[A-Z]/.test(pwd)) score++
  else if (/[a-zA-Z]/.test(pwd)) score++
  if (/\d/.test(pwd)) score++
  if (/[^a-zA-Z\d]/.test(pwd)) score++

  if (score <= 2) {
    strengthPercent.value = 25
    strengthClass.value = 'weak'
    strengthLabel.value = '弱'
  } else if (score <= 3) {
    strengthPercent.value = 55
    strengthClass.value = 'medium'
    strengthLabel.value = '中'
  } else {
    strengthPercent.value = 100
    strengthClass.value = 'strong'
    strengthLabel.value = '强'
  }
}

const changePassword = async () => {
  if (passwordForm.value.new_password !== passwordForm.value.confirm_password) {
    passwordMsg.value = '两次输入的新密码不一致'
    passwordMsgType.value = 'error'
    return
  }
  if (passwordForm.value.new_password.length < 8) {
    passwordMsg.value = '新密码长度不能少于8位'
    passwordMsgType.value = 'error'
    return
  }
  if (!/[a-zA-Z]/.test(passwordForm.value.new_password)) {
    passwordMsg.value = '新密码必须包含至少一个字母'
    passwordMsgType.value = 'error'
    return
  }
  if (!/\d/.test(passwordForm.value.new_password)) {
    passwordMsg.value = '新密码必须包含至少一个数字'
    passwordMsgType.value = 'error'
    return
  }
  if (passwordForm.value.old_password === passwordForm.value.new_password) {
    passwordMsg.value = '新密码不能与旧密码相同'
    passwordMsgType.value = 'error'
    return
  }

  passwordSaving.value = true
  passwordMsg.value = ''
  try {
    const token = localStorage.getItem('token')
    const response = await $api.put(
      `/auth/users/${userStore.userId}/password`,
      { old_password: passwordForm.value.old_password, new_password: passwordForm.value.new_password },
      { headers: { Authorization: `Bearer ${token}` } }
    )

    if (response.data.code === 200) {
      passwordMsg.value = '密码修改成功'
      passwordMsgType.value = 'success'
      passwordForm.value = { old_password: '', new_password: '', confirm_password: '' }
      strengthPercent.value = 0
      strengthClass.value = ''
      strengthLabel.value = ''
    } else {
      passwordMsg.value = response.data.message || '密码修改失败'
      passwordMsgType.value = 'error'
    }
  } catch (error) {
    passwordMsg.value = (isAxiosError(error) && error.response?.data?.message) || '密码修改失败，请稍后重试'
    passwordMsgType.value = 'error'
  } finally {
    passwordSaving.value = false
  }
}

const handleLogout = () => {
  // 清除所有 localStorage 数据
  localStorage.removeItem('token')
  localStorage.removeItem('user')
  localStorage.removeItem('app_cache')

  // 清除所有 Pinia store
  userStore.clearUser()
  eventStore.$reset()
  const cacheStore = useCacheStore()
  cacheStore.clear()

  navigateTo('/login')
}
</script>

<style scoped>
/* ===== 移动端顶部栏（桌面端隐藏） ===== */
.mobile-topbar {
  display: none;
}

.layout-container {
  display: flex;
  min-height: 100vh;
  background: #f5f7fa;
}

.sidebar {
  width: 260px;
  height: 100vh;
  position: sticky;
  top: 0;
  background: linear-gradient(180deg, #2c3e50 0%, #1a252f 100%);
  color: white;
  display: flex;
  flex-direction: column;
  box-shadow: 2px 0 10px rgba(0, 0, 0, 0.1);
  flex-shrink: 0;
  overflow-y: auto;
}

.sidebar-header {
  padding: 1.5rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.sidebar-header h2 {
  margin: 0;
  font-size: 1.3rem;
  font-weight: 600;
}

.sidebar-nav {
  flex: 1;
  padding: 1rem 0;
}

.nav-item {
  display: flex;
  align-items: center;
  padding: 0.9rem 1.5rem;
  color: rgba(255, 255, 255, 0.7);
  text-decoration: none;
  transition: all 0.3s ease;
  border-left: 3px solid transparent;
  min-height: 44px;
}

.nav-item:hover {
  background: rgba(255, 255, 255, 0.1);
  color: white;
}

.nav-item.active {
  background: rgba(102, 126, 234, 0.2);
  color: white;
  border-left-color: #667eea;
}

.nav-icon {
  font-size: 1.2rem;
  margin-right: 0.8rem;
}

.nav-text {
  font-size: 0.95rem;
}

/* 导航栏红点：有待审核的加入申请时出现在「项目管理」右侧 */
.nav-dot {
  margin-left: auto;
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  border-radius: 9px;
  background: #ef4444;
  color: #fff;
  font-size: 0.7rem;
  font-weight: 600;
  line-height: 18px;
  text-align: center;
  box-shadow: 0 0 0 2px rgba(26, 32, 53, 0.9);
  animation: nav-dot-pulse 2s ease-in-out infinite;
}

@keyframes nav-dot-pulse {
  0%, 100% { transform: scale(1); }
  50% { transform: scale(1.12); }
}

.sidebar-footer {
  padding: 1.5rem;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
}

.user-info {
  display: flex;
  align-items: center;
  margin-bottom: 1rem;
  cursor: pointer;
  padding: 0.5rem;
  border-radius: 8px;
  transition: background 0.3s ease;
}

.user-info:hover {
  background: rgba(255, 255, 255, 0.1);
}

.user-avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
  margin-right: 0.8rem;
  overflow: hidden;
  flex-shrink: 0;
}

.avatar-image {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.avatar-initial {
  font-weight: bold;
  color: white;
}

.user-details {
  flex: 1;
  min-width: 0;
}

.user-name {
  font-weight: 500;
  font-size: 0.95rem;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.user-role {
  font-size: 0.8rem;
  color: rgba(255, 255, 255, 0.6);
}

.logout-button {
  width: 100%;
  padding: 0.7rem;
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.2);
  color: white;
  border-radius: 5px;
  cursor: pointer;
  transition: all 0.3s ease;
  font-size: 0.9rem;
  min-height: 44px;
}

.logout-button:hover {
  background: rgba(255, 255, 255, 0.2);
}

.main-content {
  flex: 1;
  padding: 2rem;
  overflow-y: auto;
  min-width: 0;
}

.settings-btn {
  background: none;
  border: none;
  font-size: 1rem;
  cursor: pointer;
  padding: 0.3rem;
  opacity: 0.7;
  transition: opacity 0.3s;
}

.settings-btn:hover {
  opacity: 1;
}

.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
  padding: 1rem;
}

.settings-modal {
  background: white;
  border-radius: 12px;
  width: 100%;
  max-width: 600px;
  max-height: 85vh;
  overflow-y: auto;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.2rem 1.5rem;
  border-bottom: 1px solid #eee;
  position: sticky;
  top: 0;
  background: white;
  z-index: 10;
  border-radius: 12px 12px 0 0;
}

.modal-header h2 {
  margin: 0;
  font-size: 1.2rem;
  color: #2c3e50;
}

.close-btn {
  background: none;
  border: none;
  font-size: 1.5rem;
  cursor: pointer;
  color: #999;
  padding: 0;
  line-height: 1;
  min-width: 44px;
  min-height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.close-btn:hover {
  color: #333;
}

.modal-body {
  padding: 1.5rem;
}

.settings-tabs {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 1.5rem;
}

.tab-btn {
  flex: 1;
  padding: 0.7rem 1rem;
  border: 1px solid #ddd;
  background: white;
  cursor: pointer;
  border-radius: 6px;
  font-size: 0.9rem;
  transition: all 0.3s;
  min-height: 44px;
}

.tab-btn.active {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-color: transparent;
}

.tab-content {
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

.settings-form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.form-group label {
  font-size: 0.85rem;
  font-weight: 500;
  color: #555;
}

.form-group input {
  padding: 0.7rem;
  border: 1px solid #ddd;
  border-radius: 6px;
  font-size: 0.95rem;
  transition: border-color 0.3s;
  min-height: 44px;
  box-sizing: border-box;
}

.form-group input:focus {
  outline: none;
  border-color: #667eea;
}

.disabled-input {
  background: #f5f5f5;
  color: #999;
  cursor: not-allowed;
}

.form-actions {
  display: flex;
  gap: 0.8rem;
  margin-top: 1rem;
}

.cancel-btn, .save-btn {
  flex: 1;
  padding: 0.7rem;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 0.95rem;
  transition: all 0.3s;
  min-height: 44px;
}

.cancel-btn {
  background: #f0f0f0;
  color: #666;
}

.cancel-btn:hover {
  background: #e0e0e0;
}

.save-btn {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.save-btn:hover:not(:disabled) {
  opacity: 0.9;
}

.save-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.settings-msg {
  padding: 10px 16px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 500;
  text-align: center;
}
.settings-msg.success {
  background: #d4edda; color: #155724;
}
.settings-msg.error {
  background: #f8d7da; color: #721c24;
}

.toast-fade-enter-active, .toast-fade-leave-active { transition: all .3s ease; }
.toast-fade-enter-from, .toast-fade-leave-to { opacity: 0; transform: translateY(6px); }

.profile-avatar-section {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding-bottom: 0.5rem;
}

.section-divider {
  width: 100%;
  height: 1px;
  background: #eee;
  margin: 0.8rem 0 1.2rem;
}

/* ---- 修改密码 ---- */
.password-header {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding-bottom: 0.5rem;
  gap: 0.6rem;
}
.password-icon-ring {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: linear-gradient(135deg, #eef2ff 0%, #e8ecf8 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #667eea;
}
.password-subtitle {
  margin: 0;
  font-size: 0.85rem;
  color: #888;
}
.password-input-wrap {
  position: relative;
}
.password-input-wrap input {
  width: 100%;
  padding-right: 44px;
}
.toggle-visibility {
  position: absolute;
  right: 1px;
  top: 50%;
  transform: translateY(-50%);
  background: none;
  border: none;
  color: #aaa;
  cursor: pointer;
  padding: 8px;
  min-width: 44px;
  min-height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: color 0.2s;
}
.toggle-visibility:hover {
  color: #667eea;
}
.strength-meter {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-top: 0.4rem;
}
.strength-bar {
  flex: 1;
  height: 4px;
  background: #e8e8e8;
  border-radius: 2px;
  overflow: hidden;
}
.strength-fill {
  height: 100%;
  border-radius: 2px;
  transition: width 0.4s ease, background 0.4s ease;
}
.strength-fill.weak { background: #e74c3c; }
.strength-fill.medium { background: #f39c12; }
.strength-fill.strong { background: #27ae60; }
.strength-label {
  font-size: 0.78rem;
  font-weight: 600;
  min-width: 18px;
  text-align: right;
}
.strength-label.weak { color: #e74c3c; }
.strength-label.medium { color: #f39c12; }
.strength-label.strong { color: #27ae60; }
.field-hint {
  display: block;
  font-size: 0.78rem;
  margin-top: 0.25rem;
}
.field-hint.error { color: #e74c3c; }
.field-hint.success { color: #27ae60; }

.permissions-info {
  background: linear-gradient(135deg, #f5f7fa 0%, #e8ecf1 100%);
  padding: 1rem;
  border-radius: 8px;
  margin-bottom: 1.5rem;
}

.permissions-info h3 {
  margin: 0 0 0.5rem;
  font-size: 1rem;
  color: #2c3e50;
}

.permission-desc {
  margin: 0;
  font-size: 0.85rem;
  color: #666;
  line-height: 1.5;
}

.permissions-matrix h3 {
  margin: 0 0 1rem;
  font-size: 1rem;
  color: #2c3e50;
}

.permissions-matrix {
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
}

.matrix-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.85rem;
  min-width: 400px;
}

.matrix-table th,
.matrix-table td {
  padding: 0.7rem 0.5rem;
  text-align: center;
  border: 1px solid #e0e0e0;
}

.matrix-table th {
  background: #f8f9fa;
  font-weight: 600;
  color: #333;
}

.matrix-table th:first-child,
.matrix-table td:first-child {
  text-align: left;
  padding-left: 0.8rem;
}

.matrix-table .allowed {
  color: #27ae60;
  font-weight: bold;
}

.matrix-table .denied {
  color: #e74c3c;
}

.matrix-table tr:hover {
  background: #fafafa;
}

/* ===== 响应式：平板端 ===== */
@media (max-width: 1024px) {
  .main-content {
    padding: 1.5rem;
  }
}

/* ===== 响应式：移动端 ===== */
@media (max-width: 768px) {
  /* 显示移动端顶部栏 */
  .mobile-topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 1rem;
    height: 56px;
    background: linear-gradient(135deg, #2c3e50 0%, #1a252f 100%);
    color: white;
    position: sticky;
    top: 0;
    z-index: 100;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
  }

  .mobile-title {
    margin: 0;
    font-size: 1rem;
    font-weight: 600;
  }

  .mobile-settings-btn {
    background: none;
    border: none;
    font-size: 1.2rem;
    cursor: pointer;
    padding: 0.5rem;
    min-width: 44px;
    min-height: 44px;
    display: flex;
    align-items: center;
    justify-content: center;
  }

  /* 汉堡按钮 */
  .hamburger-btn {
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    width: 44px;
    height: 44px;
    background: none;
    border: none;
    cursor: pointer;
    padding: 0;
    gap: 5px;
  }

  .hamburger-btn span {
    display: block;
    width: 22px;
    height: 2px;
    background: white;
    border-radius: 2px;
    transition: all 0.3s ease;
  }

  .hamburger-btn.active span:nth-child(1) {
    transform: rotate(45deg) translate(5px, 5px);
  }

  .hamburger-btn.active span:nth-child(2) {
    opacity: 0;
  }

  .hamburger-btn.active span:nth-child(3) {
    transform: rotate(-45deg) translate(5px, -5px);
  }

  /* 遮罩层 */
  .mobile-overlay {
    position: fixed;
    inset: 0;
    background: rgba(0, 0, 0, 0.5);
    z-index: 200;
    animation: fadeIn 0.2s ease;
  }

  /* 侧边栏变为抽屉 */
  .layout-container {
    flex-direction: column;
  }

  .sidebar {
    position: fixed;
    top: 0;
    left: 0;
    bottom: 0;
    width: 280px;
    max-width: 85vw;
    z-index: 300;
    transform: translateX(-100%);
    transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    overflow-y: auto;
    -webkit-overflow-scrolling: touch;
  }

  .sidebar.mobile-open {
    transform: translateX(0);
  }

  .sidebar-header {
    padding: 1.2rem;
    display: flex;
    align-items: center;
    min-height: 56px;
  }

  .sidebar-header h2 {
    font-size: 1.1rem;
  }

  .sidebar-nav {
    flex: 1;
    padding: 0.5rem 0;
  }

  .nav-item {
    padding: 0.85rem 1.2rem;
    border-left: 3px solid transparent;
    min-height: 48px;
  }

  .nav-item.active {
    border-left-color: #667eea;
    border-bottom-color: transparent;
  }

  .sidebar-footer {
    padding: 1rem 1.2rem;
  }

  .main-content {
    padding: 1rem;
  }

  /* 设置弹窗移动端优化 */
  .settings-modal {
    width: 100%;
    max-width: none;
    max-height: 90vh;
    border-radius: 12px 12px 0 0;
    margin-top: auto;
  }

  .modal-header h2 {
    font-size: 1.05rem;
  }

  .modal-body {
    padding: 1rem;
  }

  .form-group input {
    font-size: 16px; /* 防止iOS自动缩放 */
  }
}

/* ===== 响应式：小屏手机 ===== */
@media (max-width: 480px) {
  .mobile-topbar {
    padding: 0 0.75rem;
    height: 50px;
  }

  .mobile-title {
    font-size: 0.9rem;
  }

  .main-content {
    padding: 0.75rem;
  }
}

/* ---- 全局 Toast ---- */
.global-toast {
  position: fixed;
  top: 24px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 3000;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 24px;
  border-radius: 10px;
  font-size: 14px;
  font-weight: 500;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.18);
  pointer-events: none;
  max-width: 90vw;
}
.global-toast.success {
  background: #d4edda;
  color: #155724;
}
.global-toast.error {
  background: #f8d7da;
  color: #721c24;
}

.global-toast-fade-enter-active,
.global-toast-fade-leave-active {
  transition: all 0.35s ease;
}
.global-toast-fade-enter-from,
.global-toast-fade-leave-to {
  opacity: 0;
  transform: translateX(-50%) translateY(-16px);
}
</style>
