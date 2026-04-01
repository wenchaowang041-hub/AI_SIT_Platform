export interface TaskListItem {
  id: string;
  task_name: string;
  test_type: string;
  target_host: string;
  status: string;
  final_verdict: string;
  created_at: string;
}

export interface TaskListResponse {
  items: TaskListItem[];
  page: number;
  page_size: number;
  total: number;
}

export interface TaskStep {
  id: number;
  step_name: string;
  step_type: string;
  status: string;
  started_at: string | null;
  finished_at: string | null;
  raw_log_path: string | null;
  result_json: Record<string, unknown> | null;
}

export interface TaskMetricsSummary {
  total_count: number;
  by_source: Record<string, number>;
  latest_metric_at: string | null;
  max_temperature_c: number | null;
  new_sel_event_count: number;
}

export interface AnalysisReportSummary {
  total_reports: number;
  latest_report_id: number | null;
  latest_verdict: string | null;
  latest_created_at: string | null;
  latest_rule_engine_version: string | null;
}

export interface AnalysisReport {
  id: number;
  summary_json: Record<string, unknown>;
  root_cause_json: Record<string, unknown>;
  anomalies_json: Record<string, unknown>;
  root_cause_candidates_json: Record<string, unknown>;
  next_actions_json: Record<string, unknown>;
  bug_draft_md: string;
  model_name: string;
  rule_engine_version: string;
  created_at: string;
}

export interface TaskDetail {
  id: string;
  task_name: string;
  test_type: string;
  target_host: string;
  status: string;
  priority: number;
  retry_count: number;
  scenario_json: Record<string, unknown>;
  final_result_json: Record<string, unknown> | null;
  final_verdict: string;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  steps: TaskStep[];
  metrics_summary: TaskMetricsSummary;
  analysis_report_summary: AnalysisReportSummary;
  report_paths: Record<string, string>;
  analysis_reports: AnalysisReport[];
}

export interface TaskArtifactsItem {
  name: string;
  path: string;
  relative_path: string;
  size_bytes: number;
  modified_at: number;
}

export interface TaskArtifactsResponse {
  task_id: string;
  artifact_dir: string;
  files: TaskArtifactsItem[];
}

export interface TaskReportContentSummary {
  markdown_preview: string;
  html_preview: string;
  json_summary: Record<string, unknown>;
}

export interface TaskReport {
  task_id: string;
  status: string;
  final_verdict: string;
  final_result_json: Record<string, unknown> | null;
  report_paths: Record<string, string>;
  content_summary: TaskReportContentSummary;
  analysis_reports: AnalysisReport[];
}

export interface CreateTaskPayload {
  task_name: string;
  test_type: string;
  target_host: string;
  priority?: number;
  scenario: {
    fio: {
      filename: string;
      rw: string;
      bs: string;
      iodepth: number;
      numjobs: number;
      runtime: number;
    };
  };
}
