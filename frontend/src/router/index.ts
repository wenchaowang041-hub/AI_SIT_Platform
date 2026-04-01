import { createRouter, createWebHistory } from "vue-router";

import CreateTaskView from "../views/CreateTaskView.vue";
import ReportView from "../views/ReportView.vue";
import TaskDetailView from "../views/TaskDetailView.vue";
import TaskListView from "../views/TaskListView.vue";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: "/",
      redirect: "/tasks"
    },
    {
      path: "/tasks",
      name: "tasks",
      component: TaskListView
    },
    {
      path: "/tasks/create",
      name: "task-create",
      component: CreateTaskView
    },
    {
      path: "/tasks/:taskId",
      name: "task-detail",
      component: TaskDetailView,
      props: true
    },
    {
      path: "/tasks/:taskId/report",
      name: "task-report",
      component: ReportView,
      props: true
    }
  ],
  scrollBehavior() {
    return { top: 0 };
  }
});

export default router;
