import axios from "axios";
import type {
  CreateTaskPayload,
  TaskArtifactsResponse,
  TaskDetail,
  TaskListResponse,
  TaskReport
} from "../types/task";

const apiBase = import.meta.env.VITE_API_BASE || "/api";

const http = axios.create({
  baseURL: apiBase,
  timeout: 15000
});

export interface ListTasksParams {
  page?: number;
  page_size?: number;
  status?: string;
  test_type?: string;
  final_verdict?: string;
  created_from?: string;
  created_to?: string;
}

export async function fetchTasks(params: ListTasksParams = {}): Promise<TaskListResponse> {
  const { data } = await http.get<TaskListResponse>("/tasks", { params });
  return data;
}

export async function createTask(payload: CreateTaskPayload): Promise<TaskDetail> {
  const { data } = await http.post<TaskDetail>("/tasks", payload);
  return data;
}

export async function fetchTaskDetail(taskId: string): Promise<TaskDetail> {
  const { data } = await http.get<TaskDetail>(`/tasks/${taskId}`);
  return data;
}

export async function fetchTaskArtifacts(taskId: string): Promise<TaskArtifactsResponse> {
  const { data } = await http.get<TaskArtifactsResponse>(`/tasks/${taskId}/artifacts`);
  return data;
}

export async function fetchTaskReport(taskId: string): Promise<TaskReport> {
  const { data } = await http.get<TaskReport>(`/tasks/${taskId}/report`);
  return data;
}
