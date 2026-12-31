<script setup lang="ts">
defineProps<{ register?: boolean }>()
</script>

<template>
  <div class="auth-scene" :class="{ register }">
    <!-- 装饰性漂浮光球，增加层次感 -->
    <div class="orb orb-1"></div>
    <div class="orb orb-2"></div>
    <div class="orb orb-3"></div>

    <!-- 细微噪点叠加层 -->
    <div class="noise-layer"></div>

    <!-- 玻璃拟态卡片 -->
    <div class="glass-card">
      <!-- 品牌头部 -->
      <div class="brand">
        <div class="brand-icon">
          <svg viewBox="0 0 32 32" width="28" height="28" fill="none" xmlns="http://www.w3.org/2000/svg">
            <rect x="2" y="4" width="28" height="24" rx="4" stroke="url(#g1)" stroke-width="2.2"/>
            <path d="M2 12h28" stroke="url(#g1)" stroke-width="2"/>
            <path d="M10 18h8M10 22h5" stroke="url(#g1)" stroke-width="1.8" stroke-linecap="round"/>
            <circle cx="24" cy="20" r="3.5" stroke="url(#g1)" stroke-width="1.8"/>
            <path d="M24 18.5v3M22.5 20h3" stroke="url(#g1)" stroke-width="1.5" stroke-linecap="round"/>
            <defs>
              <linearGradient id="g1" x1="0" y1="0" x2="32" y2="32">
                <stop stop-color="#667eea"/><stop offset="1" stop-color="#764ba2"/>
              </linearGradient>
            </defs>
          </svg>
        </div>
        <h1 class="brand-name">{{ register ? '创建账号' : 'EasyInvoice' }}</h1>
        <p class="brand-tagline">{{ register ? '注册 EasyInvoice 账号' : '财务管理系统' }}</p>
      </div>

      <slot />
      <div class="card-footer">
        <template v-if="register">已有账号？<NuxtLink to="/login" class="link">返回登录</NuxtLink></template>
        <template v-else>还没有账号？<NuxtLink to="/register" class="link">立即注册</NuxtLink></template>
      </div>
    </div>
  </div>
</template>

<style scoped>
.auth-scene {
  position: relative;
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  min-height: 100dvh;
  overflow: hidden;
  /* 高亮白色渐变，带有淡淡的薰衣草紫调 */
  background:
    linear-gradient(135deg,
      #f8f9ff 0%,
      #f0f2ff 20%,
      #fafbff 40%,
      #f5f0ff 60%,
      #f8f6ff 80%,
      #f0f4ff 100%
    );
}

/* --- 装饰光球 --- */
.orb {
  position: absolute;
  border-radius: 50%;
  filter: blur(80px);
  opacity: 0.45;
  pointer-events: none;
  will-change: transform;
}
.orb-1 {
  width: 500px; height: 500px;
  top: -15%; left: -10%;
  background: radial-gradient(circle, #c7d2fe 0%, #e0e7ff 50%, transparent 70%);
  animation: float-1 18s ease-in-out infinite;
}
.orb-2 {
  width: 400px; height: 400px;
  bottom: -10%; right: -5%;
  background: radial-gradient(circle, #ddd6fe 0%, #ede9fe 50%, transparent 70%);
  animation: float-2 22s ease-in-out infinite;
}
.orb-3 {
  width: 300px; height: 300px;
  top: 40%; right: 20%;
  background: radial-gradient(circle, #bfdbfe 0%, #dbeafe 50%, transparent 70%);
  animation: float-3 15s ease-in-out infinite;
}

@keyframes float-1 {
  0%, 100% { transform: translate(0, 0) scale(1); }
  33% { transform: translate(60px, 40px) scale(1.05); }
  66% { transform: translate(-30px, 60px) scale(0.95); }
}
@keyframes float-2 {
  0%, 100% { transform: translate(0, 0) scale(1); }
  33% { transform: translate(-50px, -30px) scale(1.08); }
  66% { transform: translate(40px, -50px) scale(0.96); }
}
@keyframes float-3 {
  0%, 100% { transform: translate(0, 0) scale(1); }
  50% { transform: translate(-70px, 30px) scale(1.1); }
}

/* --- 噪点纹理叠加层 --- */
.noise-layer {
  position: fixed;
  inset: 0;
  opacity: 0.025;
  pointer-events: none;
  background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
  background-repeat: repeat;
  background-size: 200px 200px;
}

/* --- 玻璃拟态卡片 --- */
.glass-card {
  position: relative;
  z-index: 1;
  width: 100%;
  max-width: 420px;
  margin: 0 24px;
  padding: 44px 40px 36px;
  /* 玻璃拟态 */
  background: rgba(255, 255, 255, 0.55);
  backdrop-filter: blur(24px) saturate(1.4);
  -webkit-backdrop-filter: blur(24px) saturate(1.4);
  border: 1px solid rgba(255, 255, 255, 0.7);
  border-radius: 24px;
  box-shadow:
    0 8px 32px rgba(102, 126, 234, 0.08),
    0 2px 8px rgba(0, 0, 0, 0.03),
    inset 0 1px 0 rgba(255, 255, 255, 0.8);
  /* 入场动画 */
  animation: card-in 0.6s cubic-bezier(0.16, 1, 0.3, 1) both;
}

@keyframes card-in {
  from {
    opacity: 0;
    transform: translateY(24px) scale(0.97);
  }
}

/* --- 品牌 --- */
.brand {
  text-align: center;
  margin-bottom: 36px;
}

.brand-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 52px;
  height: 52px;
  border-radius: 16px;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.1) 0%, rgba(118, 75, 162, 0.1) 100%);
  border: 1px solid rgba(102, 126, 234, 0.15);
  margin-bottom: 16px;
}

.brand-name {
  font-size: 1.55rem;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: #1e293b;
  margin: 0 0 4px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.brand-tagline {
  font-size: 0.85rem;
  color: #94a3b8;
  margin: 0;
  letter-spacing: 0.04em;
}


.register { padding: 32px 20px; }
.register .glass-card { max-width: 520px; margin: 0; padding: 40px 36px 36px; }
.register .brand { margin-bottom: 24px; }
.card-footer {
  margin-top: 28px;
  padding-top: 20px;
  border-top: 1px solid rgba(148, 163, 184, 0.12);
  text-align: center;
  font-size: 0.85rem;
  color: #94a3b8;
}

.link {
  color: #667eea;
  text-decoration: none;
  font-weight: 600;
  transition: color 0.2s;
}

.link:hover {
  color: #764ba2;
}
@media (max-width: 1024px) {
  .glass-card {
    max-width: 400px;
    padding: 40px 36px 32px;
  }
}

/* 手机 */
@media (max-width: 768px) {
  .auth-scene {
    padding: 24px 16px;
    align-items: flex-start;
    padding-top: 12vh;
  }

  .glass-card {
    margin: 0;
    padding: 36px 28px 30px;
    border-radius: 20px;
  }

  .orb-1 { width: 350px; height: 350px; }
  .orb-2 { width: 280px; height: 280px; }
  .orb-3 { width: 200px; height: 200px; }
}

/* 小屏手机 */
@media (max-width: 480px) {
  .auth-scene {
    padding: 16px 12px;
    padding-top: 8vh;
  }

  .glass-card {
    padding: 32px 22px 26px;
    border-radius: 18px;
  }

  .brand-icon {
    width: 46px;
    height: 46px;
    border-radius: 14px;
    margin-bottom: 12px;
  }

  .brand-name {
    font-size: 1.35rem;
  }

  .brand-tagline {
    font-size: 0.8rem;
  }

  .brand {
    margin-bottom: 28px;
  }

  .card-footer {
    margin-top: 22px;
    padding-top: 16px;
    font-size: 0.82rem;
  }

  /* 小屏减少动画 */
  .orb { opacity: 0.3; }
}

/* 超小屏手机 */
@media (max-width: 375px) {
  .glass-card {
    padding: 28px 18px 22px;
    border-radius: 16px;
  }

  .brand-name {
    font-size: 1.25rem;
  }
}

@media (max-width: 768px) {
  .register { padding: 6vh 16px 20px; }
  .register .glass-card { padding: 32px 24px 28px; }
}
@media (max-width: 480px) {
  .register { padding: 4vh 10px 12px; }
  .register .glass-card { padding: 28px 18px 24px; }
}
@media (prefers-reduced-motion: reduce) {
  .orb, .glass-card { animation: none; }
}
</style>
