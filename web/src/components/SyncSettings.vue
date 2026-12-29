<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { discardTaskConflict, requestSync, syncStatus } from '../lib/sync'
import { getTask } from '../lib/tasks'

const conflict = computed(() => syncStatus.task_conflict)
const taskName = ref('')
const stepName = ref('')
const discardError = ref('')
const labels = {
  offline: '离线', connecting: '正在同步', synced: '已同步',
  pending: '等待同步', conflict: '同步冲突', error: '同步失败',
}

watch(() => conflict.value?.operation.operation_id, async (id, _, onCleanup) => {
  taskName.value = ''
  stepName.value = ''
  discardError.value = ''
  const op = conflict.value?.operation
  if (!id || !op) return
  let active = true
  onCleanup(() => { active = false })
  try {
    const task = await getTask(op.task_id)
    if (active) {
      taskName.value = task.title
      stepName.value = task.steps.find(step => step.id === op.step_id)?.title ?? ''
    }
  } catch {
    // A deleted task may no longer be readable. Keep the operation identifiable.
    if (active) taskName.value = '任务编号 ' + op.task_id
  }
}, { immediate: true })

function discard(id: string) {
  try {
    discardTaskConflict(id)
  } catch {
    discardError.value = '无法更新本地队列，请检查浏览器存储后重试。'
  }
}
</script>

<template>
  <div class="sync-panel">
    <div class="sync-summary" role="status">
      <strong v-if="conflict">{{ syncStatus.conflict_count }} 项冲突</strong>
      <strong v-else>{{ labels[syncStatus.phase] }}</strong>
      <span>{{ syncStatus.pending_count }} 项待同步</span>
    </div>
    <div v-if="conflict" :key="conflict.operation.operation_id" class="sync-problem">
      <h3>同步冲突</h3>
      <strong>{{ taskName || '正在读取任务…' }}</strong>
      <p>
        <template v-if="conflict.operation.kind === 'task_occurrence_step_completion'">
          {{ conflict.operation.occurrence_key }} ·
        </template>
        {{ conflict.operation.completed ? '勾选步骤' : '取消勾选步骤' }}<span v-if="stepName">「{{ stepName }}」</span>
      </p>
      <p>{{ conflict.error?.message || '任务已发生变化，无法应用这次离线操作。' }}</p>
      <p>丢弃后将保留服务器上的任务状态，继续同步后续操作。</p>
      <button type="button" class="m3-button m3-button--filled"
        @click="discard(conflict.operation.operation_id)">丢弃此操作</button>
      <p v-if="discardError" role="alert">{{ discardError }}</p>
    </div>
    <div v-else-if="syncStatus.phase === 'error'">
      <p>{{ syncStatus.error?.message }}</p>
      <button class="m3-button m3-button--text" type="button" @click="requestSync()">重试同步</button>
    </div>
  </div>
</template>

<style scoped>
.sync-panel { padding: 20px; overflow-wrap: anywhere; }
.sync-summary { display: flex; justify-content: space-between; gap: 8px; }
.sync-summary span, .sync-problem p { color: var(--m3-on-surface-variant); }
.sync-problem { margin-top: 16px; padding-top: 16px; border-top: 1px solid var(--m3-outline-variant); }
.sync-problem h3 { margin: 0 0 12px; color: var(--m3-error); font-size: 18px; }
.sync-problem p { margin: 6px 0; line-height: 1.6; }
.sync-problem button { margin-top: 10px; }
</style>
