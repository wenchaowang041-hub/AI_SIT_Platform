<template>
  <el-container class="app-shell">
    <el-aside width="220px" class="app-sidebar">
      <div class="brand">AI-SIT Platform</div>
      <el-menu
        :default-active="activePath"
        class="nav-menu"
        router
      >
        <el-menu-item index="/tasks">任务列表</el-menu-item>
        <el-menu-item index="/tasks/create">创建任务</el-menu-item>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="app-header">
        <div>
          <div class="page-title">AI-SIT 内部工具</div>
          <div class="page-subtitle">用于演示任务创建、调度结果查看和报告浏览</div>
        </div>
      </el-header>

      <el-main class="app-main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { useRoute } from "vue-router";

const route = useRoute();
const activePath = computed(() => {
  if (route.path.startsWith("/tasks/create")) {
    return "/tasks/create";
  }
  return "/tasks";
});
</script>

<style scoped>
.app-shell {
  min-height: 100vh;
  background: #f5f7fa;
}

.app-sidebar {
  background: #1f2937;
  color: #fff;
  border-right: 1px solid #111827;
}

.brand {
  padding: 20px 18px;
  font-size: 18px;
  font-weight: 700;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

.nav-menu {
  border-right: none;
  background: transparent;
}

.nav-menu :deep(.el-menu-item) {
  color: rgba(255, 255, 255, 0.88);
}

.nav-menu :deep(.el-menu-item.is-active) {
  color: #fff;
  background: #374151;
}

.app-header {
  display: flex;
  align-items: center;
  background: #fff;
  border-bottom: 1px solid #e5e7eb;
}

.page-title {
  font-size: 20px;
  font-weight: 700;
  color: #111827;
}

.page-subtitle {
  margin-top: 4px;
  color: #6b7280;
  font-size: 13px;
}

.app-main {
  padding: 24px;
}
</style>
