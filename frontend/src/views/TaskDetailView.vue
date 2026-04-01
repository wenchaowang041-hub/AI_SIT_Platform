<template>
  <div class="page-stack" v-loading="loading">
    <el-card shadow="never">
      <template #header>
        <div class="section-header">
          <span>任务详情</span>
          <div class="section-actions">
            <el-button @click="loadTask">刷新</el-button>
            <el-button type="primary" :disabled="!task" @click="openReport">查看报告</el-button>
          </div>
        </div>
      </template>

      <el-descriptions v-if="task" :column="2" border>
        <el-descriptions-item label="ID">{{ task.id }}</el-descriptions-item>
        <el-descriptions-item label="Task Name">{{ task.task_name }}</el-descriptions-item>
        <el-descriptions-item label="Target Host">{{ task.target_host }}</el-descriptions-item>
        <el-descriptions-item label="Test Type">{{ task.test_type }}</el-descriptions-item>
        <el-descriptions-item label="Status">
          <el-tag :type="statusTagType(task.status)">{{ task.status }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="Final Verdict">
          <el-tag :type="statusTagType(task.final_verdict)">{{ task.final_verdict }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="Created At">{{ formatDateTime(task.created_at) }}</el-descriptions-item>
        <el-descriptions-item label="Started At">{{ formatDateTime(task.started_at) }}</el-descriptions-item>
        <el-descriptions-item label="Finished At">{{ formatDateTime(task.finished_at) }}</el-descriptions-item>
        <el-descriptions-item label="Retry Count">{{ task.retry_count }}</el-descriptions-item>
      </el-descriptions>
    </el-card>

    <el-row :gutter="16">
      <el-col :lg="12" :md="24">
        <el-card shadow="never" class="full-height">
          <template #header><span>fio 结果摘要</span></template>
          <el-descriptions :column="1" border size="small">
            <el-descriptions-item label="执行状态">{{ executionStatus }}</el-descriptions-item>
            <el-descriptions-item label="read_bw_mib">{{ fioResult.read_bw_mib ?? "-" }}</el-descriptions-item>
            <el-descriptions-item label="read_iops">{{ fioResult.read_iops ?? "-" }}</el-descriptions-item>
            <el-descriptions-item label="write_bw_mib">{{ fioResult.write_bw_mib ?? "-" }}</el-descriptions-item>
            <el-descriptions-item label="raw log">{{ executionRawLogPath }}</el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>

      <el-col :lg="12" :md="24">
        <el-card shadow="never" class="full-height">
          <template #header><span>Collector 摘要</span></template>
          <el-descriptions :column="1" border size="small">
            <el-descriptions-item label="sensor samples">
              {{ collectorSummary.sensor_samples?.length ?? 0 }}
            </el-descriptions-item>
            <el-descriptions-item label="sel events">
              {{ collectorSummary.sel_events?.length ?? 0 }}
            </el-descriptions-item>
            <el-descriptions-item label="new sel events">
              {{ collectorSummary.new_sel_events?.length ?? 0 }}
            </el-descriptions-item>
            <el-descriptions-item label="max temperature">
              {{ collectorSummary.max_temperature_c ?? task?.metrics_summary.max_temperature_c ?? "-" }}
            </el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="16">
      <el-col :lg="12" :md="24">
        <el-card shadow="never" class="full-height">
          <template #header><span>分析摘要</span></template>
          <el-space wrap>
            <el-tag :type="statusTagType(analysisResult.verdict)">{{ analysisResult.verdict || task?.final_verdict || "unknown" }}</el-tag>
            <el-tag type="info">Reports {{ task?.analysis_report_summary.total_reports ?? 0 }}</el-tag>
          </el-space>

          <div class="summary-block">
            <div class="summary-title">Anomalies</div>
            <el-empty v-if="anomalies.length === 0" description="暂无异常" :image-size="56" />
            <ul v-else class="simple-list">
              <li v-for="item in anomalies" :key="item">{{ item }}</li>
            </ul>
          </div>

          <div class="summary-block">
            <div class="summary-title">Next Actions</div>
            <el-empty v-if="nextActions.length === 0" description="暂无建议" :image-size="56" />
            <ul v-else class="simple-list">
              <li v-for="item in nextActions" :key="item">{{ item }}</li>
            </ul>
          </div>
        </el-card>
      </el-col>

      <el-col :lg="12" :md="24">
        <el-card shadow="never" class="full-height">
          <template #header><span>SEL / Sensor 摘要</span></template>
          <el-descriptions :column="1" border size="small">
            <el-descriptions-item label="metrics count">{{ task?.metrics_summary.total_count ?? 0 }}</el-descriptions-item>
            <el-descriptions-item label="ipmi_sensor">
              {{ task?.metrics_summary.by_source?.ipmi_sensor ?? 0 }}
            </el-descriptions-item>
            <el-descriptions-item label="ipmi_sel">
              {{ task?.metrics_summary.by_source?.ipmi_sel ?? 0 }}
            </el-descriptions-item>
            <el-descriptions-item label="new sel event count">
              {{ task?.metrics_summary.new_sel_event_count ?? 0 }}
            </el-descriptions-item>
            <el-descriptions-item label="latest metric at">
              {{ formatDateTime(task?.metrics_summary.latest_metric_at) }}
            </el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never">
      <template #header><span>Steps</span></template>
      <el-table :data="task?.steps ?? []" stripe>
        <el-table-column prop="step_name" label="Step" min-width="160" />
        <el-table-column prop="step_type" label="Type" width="120" />
        <el-table-column label="Status" width="120">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="Started At" min-width="170">
          <template #default="{ row }">
            {{ formatDateTime(row.started_at) }}
          </template>
        </el-table-column>
        <el-table-column label="Finished At" min-width="170">
          <template #default="{ row }">
            {{ formatDateTime(row.finished_at) }}
          </template>
        </el-table-column>
        <el-table-column prop="raw_log_path" label="Raw Log" min-width="280" />
      </el-table>
    </el-card>

    <el-card shadow="never">
      <template #header>
        <div class="section-header">
          <span>Artifacts</span>
          <span class="muted">{{ artifacts?.artifact_dir || "-" }}</span>
        </div>
      </template>

      <el-table :data="artifacts?.files ?? []" stripe>
        <el-table-column prop="name" label="Name" min-width="220" />
        <el-table-column prop="relative_path" label="Relative Path" min-width="220" />
        <el-table-column label="Size" width="120">
          <template #default="{ row }">
            {{ row.size_bytes }} B
          </template>
        </el-table-column>
        <el-table-column label="Modified At" min-width="180">
          <template #default="{ row }">
            {{ formatDateTime(new Date(row.modified_at * 1000).toISOString()) }}
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage } from "element-plus";

import { fetchTaskArtifacts, fetchTaskDetail } from "../api/task";
import type { AnalysisReport, TaskArtifactsResponse, TaskDetail } from "../types/task";
import { asStringList, formatDateTime, statusTagType } from "../utils/display";

const route = useRoute();
const router = useRouter();
const loading = ref(false);
const task = ref<TaskDetail | null>(null);
const artifacts = ref<TaskArtifactsResponse | null>(null);

const taskId = computed(() => String(route.params.taskId || ""));

const finalResult = computed<Record<string, any>>(() => (task.value?.final_result_json as Record<string, any>) || {});
const executionResult = computed<Record<string, any>>(() => finalResult.value.execution_result || {});
const collectorSummary = computed<Record<string, any>>(() => finalResult.value.collector_summary || {});
const latestAnalysisReport = computed<AnalysisReport | null>(() => {
  const reports = task.value?.analysis_reports || [];
  return reports.length > 0 ? reports[reports.length - 1] : null;
});
const analysisResult = computed<Record<string, any>>(() => {
  const result = finalResult.value.analysis_result;
  if (result) {
    return result;
  }
  return {
    verdict: latestAnalysisReport.value?.summary_json?.verdict,
    anomalies: latestAnalysisReport.value?.anomalies_json?.items || [],
    next_actions: latestAnalysisReport.value?.next_actions_json?.items || []
  };
});
const fioResult = computed<Record<string, any>>(() => executionResult.value.result || {});
const executionStatus = computed(() => executionResult.value.status || "-");
const executionRawLogPath = computed(() => executionResult.value.raw_log_path || "-");
const anomalies = computed(() => asStringList(analysisResult.value.anomalies));
const nextActions = computed(() => asStringList(analysisResult.value.next_actions));

async function loadTask() {
  if (!taskId.value) {
    return;
  }
  loading.value = true;
  try {
    const [detail, artifactData] = await Promise.all([
      fetchTaskDetail(taskId.value),
      fetchTaskArtifacts(taskId.value)
    ]);
    task.value = detail;
    artifacts.value = artifactData;
  } catch (error) {
    ElMessage.error("任务详情加载失败");
    console.error(error);
  } finally {
    loading.value = false;
  }
}

function openReport() {
  if (!taskId.value) {
    return;
  }
  void router.push({ name: "task-report", params: { taskId: taskId.value } });
}

watch(taskId, () => {
  void loadTask();
});

onMounted(() => {
  void loadTask();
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

.summary-block + .summary-block {
  margin-top: 18px;
}

.summary-title {
  margin: 16px 0 8px;
  font-weight: 600;
  color: #111827;
}

.simple-list {
  margin: 0;
  padding-left: 18px;
  color: #374151;
}

.simple-list li + li {
  margin-top: 6px;
}

.muted {
  color: #6b7280;
  font-size: 13px;
}
</style>
