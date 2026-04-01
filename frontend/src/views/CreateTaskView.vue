<template>
  <el-card shadow="never">
    <template #header>
      <div class="card-header">
        <span>创建任务</span>
      </div>
    </template>

    <el-form
      ref="formRef"
      :model="form"
      :rules="rules"
      label-width="140px"
      class="task-form"
    >
      <el-row :gutter="20">
        <el-col :md="12" :sm="24">
          <el-form-item label="Task Name" prop="task_name">
            <el-input v-model="form.task_name" />
          </el-form-item>
        </el-col>
        <el-col :md="12" :sm="24">
          <el-form-item label="Target Host" prop="target_host">
            <el-input v-model="form.target_host" />
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :md="12" :sm="24">
          <el-form-item label="Test Type" prop="test_type">
            <el-select v-model="form.test_type" style="width: 100%">
              <el-option label="storage" value="storage" />
              <el-option label="memory" value="memory" />
              <el-option label="system" value="system" />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :md="12" :sm="24">
          <el-form-item label="fio filename" prop="fio.filename">
            <el-input v-model="form.fio.filename" />
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :md="8" :sm="24">
          <el-form-item label="rw" prop="fio.rw">
            <el-select v-model="form.fio.rw" style="width: 100%">
              <el-option label="randread" value="randread" />
              <el-option label="read" value="read" />
              <el-option label="randwrite" value="randwrite" />
              <el-option label="write" value="write" />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :md="8" :sm="24">
          <el-form-item label="bs" prop="fio.bs">
            <el-input v-model="form.fio.bs" />
          </el-form-item>
        </el-col>
        <el-col :md="8" :sm="24">
          <el-form-item label="iodepth" prop="fio.iodepth">
            <el-input-number v-model="form.fio.iodepth" :min="1" style="width: 100%" />
          </el-form-item>
        </el-col>
      </el-row>

      <el-row :gutter="20">
        <el-col :md="12" :sm="24">
          <el-form-item label="numjobs" prop="fio.numjobs">
            <el-input-number v-model="form.fio.numjobs" :min="1" style="width: 100%" />
          </el-form-item>
        </el-col>
        <el-col :md="12" :sm="24">
          <el-form-item label="runtime" prop="fio.runtime">
            <el-input-number v-model="form.fio.runtime" :min="1" style="width: 100%" />
          </el-form-item>
        </el-col>
      </el-row>

      <el-form-item>
        <el-button @click="resetForm">重置</el-button>
        <el-button type="primary" :loading="submitting" @click="submitForm">创建任务</el-button>
      </el-form-item>
    </el-form>
  </el-card>
</template>

<script setup lang="ts">
import { reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage, type FormInstance, type FormRules } from "element-plus";

import { createTask } from "../api/task";

const router = useRouter();
const formRef = ref<FormInstance>();
const submitting = ref(false);

const createInitialForm = () => ({
  task_name: "fio_local_demo",
  test_type: "storage",
  target_host: "127.0.0.1",
  fio: {
    filename: "E:/72785/Codex/AI重点工作/backend/artifacts/fio-test.img",
    rw: "randread",
    bs: "4k",
    iodepth: 1,
    numjobs: 1,
    runtime: 30
  }
});

const form = reactive(createInitialForm());

const rules: FormRules<typeof form> = {
  task_name: [{ required: true, message: "请输入 task_name", trigger: "blur" }],
  target_host: [{ required: true, message: "请输入 target_host", trigger: "blur" }],
  test_type: [{ required: true, message: "请选择 test_type", trigger: "change" }],
  "fio.filename": [{ required: true, message: "请输入 fio filename", trigger: "blur" }],
  "fio.rw": [{ required: true, message: "请选择 rw", trigger: "change" }],
  "fio.bs": [{ required: true, message: "请输入 bs", trigger: "blur" }]
};

function resetForm() {
  Object.assign(form, createInitialForm());
  formRef.value?.clearValidate();
}

async function submitForm() {
  const valid = await formRef.value?.validate().catch(() => false);
  if (!valid) {
    return;
  }

  submitting.value = true;
  try {
    const task = await createTask({
      task_name: form.task_name,
      test_type: form.test_type,
      target_host: form.target_host,
      priority: 0,
      scenario: {
        fio: {
          filename: form.fio.filename,
          rw: form.fio.rw,
          bs: form.fio.bs,
          iodepth: form.fio.iodepth,
          numjobs: form.fio.numjobs,
          runtime: form.fio.runtime
        }
      }
    });

    ElMessage.success("任务创建成功");
    await router.push({ name: "task-detail", params: { taskId: task.id } });
  } catch (error) {
    ElMessage.error("任务创建失败");
    console.error(error);
  } finally {
    submitting.value = false;
  }
}
</script>

<style scoped>
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.task-form {
  max-width: 980px;
}
</style>
