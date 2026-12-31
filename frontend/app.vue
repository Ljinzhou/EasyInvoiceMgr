<template>
  <NuxtLayout>
    <NuxtPage />
  </NuxtLayout>
</template>

<script setup lang="ts">
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

html {
  scroll-behavior: smooth;
  -webkit-text-size-adjust: 100%;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
  -webkit-tap-highlight-color: transparent;
  touch-action: manipulation;
  min-height: 100vh;
  min-height: 100dvh;
}

/* iOS 安全区域支持 */
body::before {
  content: '';
  display: block;
  height: env(safe-area-inset-top);
}

/* 防止 iOS 在字号小于 16px 的输入框上自动缩放 */
@media (max-width: 768px) {
  input[type="text"],
  input[type="password"],
  input[type="email"],
  input[type="tel"],
  input[type="number"],
  input[type="search"],
  input[type="url"],
  input[type="date"],
  input[type="datetime-local"],
  select,
  textarea {
    font-size: 16px !important;
  }
}

/* 移动端通用底座（仅小屏生效，避免影响桌面布局） */
@media (max-width: 768px) {
  /* 底部安全区：为固定底部操作区/iPhone home indicator 预留空间 */
  .safe-area-bottom {
    padding-bottom: calc(1rem + env(safe-area-inset-bottom));
  }

  /* 通用表格横向滚动容器：表格列多时保持可读宽度，由容器产生滚动 */
  .table-scroll {
    display: block;
    width: 100%;
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
    overscroll-behavior-x: contain;
  }
  .table-scroll > table {
    min-width: 640px;
  }

  /* 通用弹窗底座：宽度自适应、限制高度、避免超出视口 */
  .modal-overlay {
    padding: max(1rem, env(safe-area-inset-top)) 1rem max(1rem, env(safe-area-inset-bottom));
  }
  .modal-content,
  .confirm-modal,
  .member-modal {
    width: min(100%, 520px);
    max-height: calc(100dvh - 2rem);
    overflow-y: auto;
    -webkit-overflow-scrolling: touch;
  }

  /* 长文本/错误信息在小屏允许换行，避免被省略号截断到不可读 */
  .ipl-error,
  .history-error {
    max-width: none;
    white-space: normal;
    overflow: visible;
    text-overflow: clip;
    overflow-wrap: anywhere;
  }
}

/* 遵循减少动效偏好设置 */
@media (prefers-reduced-motion: reduce) {
  * {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
</style>