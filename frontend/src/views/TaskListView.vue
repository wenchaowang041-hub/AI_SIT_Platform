<template>
  <div class="page-stack">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span>任务列表</span>
          <div class="card-actions">
            <el-button @click="resetFilters">重置筛选</el-button>
            <el-button type="primary" @click="loadTasks">刷新</el-button>
          </div>
        </div>
      </template>

      <el-form :inline="true" :model="filters" class="filter-form">
        <el-form-item label="状态">
          <el-select v-model="filters.status" placeholder="全部状态" clearable style="width: 160px">
            <el-option label="pending" value="pending" />
            <el-option label="running" value="running" />
            <el-option label="collecting" value="collecting" />
            <el-option label="analyzing" value="analyzing" />
            <el-option label="done" value="done" />
            <el-option label="failed" value="failed" />
          </el-select>
        </el-form-item>

        <el-form-item label="测试类型">
          <el-input v-model="filters.test_type" placeholder="如 storage" clearable style="width: 180px" />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="applyFilters">查询</el-button>
        </el-form-item>
      </el-form>

      <el-table
        v-loading="loading"
        :data="tasks"
        stripe
        style="width: 100%"
        @row-click="goToDetail"
      >
        <el-table-column prop="id" label="ID" min-width="250" />
        <el-table-column prop="task_name" label="Task Name" min-width="180" />
        <el-table-column prop="test_type" label="Test Type" width="120" />
        <el-table-column label="Status" width="120">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="Final Verdict" width="140">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.final_verdict)">{{ row.final_verdict }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="Created At" min-width="180">
          <template #default="{ row }">
            {{ formatDateTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click.stop="goToDetail(row)">查看</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination">
        <el-pagination
          background
          layout="total, sizes, prev, pager, next"
          :current-page="filters.page"
          :page-size="filters.page_size"
          :page-sizes="[10, 20, 50]"
          :total="total"
          @current-change="handlePageChange"
          @size-change="handlePageSizeChange"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";

import { fetchTasks } from "../api/task";
import type { TaskListItem } from "../types/task";
import { formatDateTime, statusTagType } from "../utils/display";

const router = useRouter();
const loading = ref(false);
const tasks = ref<TaskListItem[]>([]);
const total = ref(0);

const filters = reactive({
  page: 1,
  page_size: 10,
  status: "",
  test_type: ""
});

async function loadTasks() {
  loading.value = true;
  try {
    const response = await fetchTasks({
      page: filters.page,
      page_size: filters.page_size,
      status: filters.status || undefined,
      test_type: filters.test_type || undefined
    });
    tasks.value = response.items;
    total.value = response.total;
  } catch (error) {
    ElMessage.error("任务列表加载失败");
    console.error(error);
  } finally {
    loading.value = false;
  }
}

function applyFilters() {
  filters.page = 1;
  void loadTasks();
}

function resetFilters() {
  filters.page = 1;
  filters.page_size = 10;
  filters.status = "";
  filters.test_type = "";
  void loadTasks();
}

function handlePageChange(page: number) {
  filters.page = page;
  void loadTasks();
}

function handlePageSizeChange(pageSize: number) {
  filters.page = 1;
  filters.page_size = pageSize;
  void loadTasks();
}

function goToDetail(row: TaskListItem) {
  void router.push({ name: "task-detail", params: { taskId: row.id } });
}

onMounted(() => {
  void loadTasks();
});
</script>

<style scoped>
.page-stack {
  display: grid;
  gap: 16px;
}

.card-header,
.card-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.filter-form {
  margin-bottom: 16px;
}

.pagination {
  display: flex;
  justify-content: flex-end;
  margin-top: 20px;
}
</style>
