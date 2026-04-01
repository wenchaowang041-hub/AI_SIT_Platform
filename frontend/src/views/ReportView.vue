<template>
  <div class="page-stack" v-loading="loading">
    <el-card shadow="never">
      <template #header>
        <div class="section-header">
          <span>报告查看</span>
          <div class="section-actions">
            <el-button @click="loadReport">刷新</el-button>
            <el-button @click="goBack">返回任务详情</el-button>
          </div>
        </div>
      </template>

      <el-descriptions v-if="report" :column="2" border>
        <el-descriptions-item label="Task ID">{{ report.task_id }}</el-descriptions-item>
        <el-descriptions-item label="Status">
          <el-tag :type="statusTagType(report.status)">{{ report.status }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="Final Verdict">
          <el-tag :type="statusTagType(report.final_verdict)">{{ report.final_verdict }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="HTML Path">{{ report.report_paths.html_path || "-" }}</el-descriptions-item>
        <el-descriptions-item label="Markdown Path">{{ report.report_paths.markdown_path || "-" }}</el-descriptions-item>
        <el-descriptions-item label="JSON Path">{{ report.report_paths.json_path || "-" }}</el-descriptions-item>
      </el-descriptions>
    </el-card>

    <el-row :gutter="16">
      <el-col :lg="12" :md="24">
        <el-card shadow="never" class="full-height">
          <template #header><span>Markdown 摘要</span></template>
          <pre class="report-preview">{{ report?.content_summary.markdown_preview || "暂无 markdown 报告" }}</pre>
        </el-card>
      </el-col>

      <el-col :lg="12" :md="24">
        <el-card shadow="never" class="full-height">
          <template #header><span>HTML 摘要</span></template>
          <div
            v-if="report?.content_summary.html_preview"
            class="html-preview"
            v-html="report.content_summary.html_preview"
          />
          <el-empty v-else description="暂无 html 报告" :image-size="56" />
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never">
      <template #header><span>JSON 摘要</span></template>
      <pre class="report-preview">{{ jsonSummary }}</pre>
    </el-card>

    <el-card shadow="never">
      <template #header><span>分析报告记录</span></template>
      <el-timeline>
        <el-timeline-item
          v-for="item in report?.analysis_reports || []"
          :key="item.id"
          :timestamp="formatDateTime(item.created_at)"
        >
          <div class="timeline-title">
            Report #{{ item.id }} · {{ item.model_name }} · {{ item.rule_engine_version }}
          </div>
          <div class="timeline-content">
            {{ item.summary_json.verdict || "-" }}
          </div>
        </el-timeline-item>
      </el-timeline>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage } from "element-plus";

import { fetchTaskReport } from "../api/task";
import type { TaskReport } from "../types/task";
import { formatDateTime, statusTagType, summarizeObject } from "../utils/display";

const route = useRoute();
const router = useRouter();
const loading = ref(false);
const report = ref<TaskReport | null>(null);

const taskId = computed(() => String(route.params.taskId || ""));
const jsonSummary = computed(() => summarizeObject(report.value?.content_summary.json_summary || {}));

async function loadReport() {
  if (!taskId.value) {
    return;
  }
  loading.value = true;
  try {
    report.value = await fetchTaskReport(taskId.value);
  } catch (error) {
    ElMessage.error("报告加载失败");
    console.error(error);
  } finally {
    loading.value = false;
  }
}

function goBack() {
  if (!taskId.value) {
    return;
  }
  void router.push({ name: "task-detail", params: { taskId: taskId.value } });
}

watch(taskId, () => {
  void loadReport();
});

onMounted(() => {
  void loadReport();
});
</script>

<style scoped>
.page-stack {
  display: grid;
  gap: 16px;
}

.section-header,
.section-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.full-height {
  height: 100%;
}

.report-preview {
  margin: 0;
  padding: 12px;
  overflow: auto;
  white-space: pre-wrap;
  word-break: break-word;
  border-radius: 8px;
  background: #f8fafc;
  color: #1f2937;
  font-family: Consolas, "Courier New", monospace;
  line-height: 1.5;
}

.html-preview {
  padding: 12px;
  border-radius: 8px;
  background: #f8fafc;
  color: #1f2937;
}

.timeline-title {
  font-weight: 600;
  color: #111827;
}

.timeline-content {
  margin-top: 4px;
  color: #4b5563;
}
</style>
