<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from 'vue'
import { BookOpen, ChevronDown, Clock, Plus, Sparkles, Trash2 } from 'lucide-vue-next'
import { failure, localFailure, type Failure } from '../lib/api'
import {
  createMemory, deleteMemory, getMemorySettings, getMemorySuggestions, kindLabels,
  listMemories, restoreMemory, saveMemorySettings, updateMemory,
  type Memory, type MemoryCursor, type MemoryDraft, type MemoryKind,
  type MemorySettings, type MemorySuggestion,
} from '../lib/memories'
import { useSyncRefresh } from '../lib/use-sync-refresh'
import StatusMessage from './StatusMessage.vue'

const settings = ref<MemorySettings | null>(null)
const open = ref(false)
const items = ref<Memory[]>([])
const cursor = ref<MemoryCursor | null>(null)
const active = ref(true)
const search = ref('')
const query = ref('')
const filter = ref<MemoryKind | ''>('')
const pending = ref(false)
const loading = ref(false)
const error = ref<Failure | null>(null)
const notice = ref('')
const suggestions = ref<MemorySuggestion[]>([])
const patternNote = ref('')
const editing = ref<Memory | null>(null)
const draft = ref<MemoryDraft | null>(null)
const tagText = ref('')
const titleField = ref<HTMLInputElement>()
const removing = ref('')
let revision = 0
let operation = ''
const source = { manual: '手动添加', review_proposal: '来自复盘', ai_tool: '来自对话' }
const templates: MemoryDraft[] = [
  { title: '学习方法', content: '', kind: 'preference', tags: ['学习'] },
  { title: '专注与休息', content: '', kind: 'preference', tags: ['专注'] },
  { title: '日常作息', content: '', kind: 'constraint', tags: ['生活', '作息'] },
  { title: '运动习惯', content: '', kind: 'preference', tags: ['运动'] },
  { title: '阶段目标', content: '', kind: 'goal', tags: ['学习'] },
]
const hints: Record<string, string> = {
  学习方法: '例如，复习英语时先默写单词，再做听力练习。',
  专注与休息: '例如，专注 40 分钟后留 10 分钟休息。',
  日常作息: '例如，每晚 23 点后不安排学习，周末除外。',
  运动习惯: '例如，周二和周四傍晚喜欢跑步半小时。',
  阶段目标: '例如，本学期希望每周读完两篇专业论文。',
}
const enabled = computed(() => settings.value?.enabled === true)

async function load(more = false) {
  const current = ++revision
  loading.value = true
  error.value = null
  try {
    const [state, page] = await Promise.all([
      getMemorySettings(),
      open.value ? listMemories(active.value ? 'active' : 'trashed', query.value,
        filter.value, more ? cursor.value : null) : null,
    ])
    if (current !== revision) return
    settings.value = state
    if (!state.enabled) clearPatterns()
    if (page) {
      items.value = more ? [...items.value, ...page.items] : page.items
      cursor.value = page.next_cursor
    }
  } catch (reason) {
    if (current === revision) error.value = failure(reason)
  } finally {
    if (current === revision) loading.value = false
  }
}

function clearPatterns() {
  suggestions.value = []
  patternNote.value = ''
}

async function change(action: () => Promise<unknown>, message: string) {
  if (pending.value) return
  pending.value = true
  notice.value = ''
  error.value = null
  try {
    await action()
    draft.value = null
    removing.value = ''
    clearPatterns()
    notice.value = message
    await load()
  } catch (reason) {
    error.value = failure(reason)
  } finally {
    pending.value = false
  }
}

function move(item: Memory, restore: boolean) {
  const action = restore ? restoreMemory : deleteMemory
  void change(() => action(item, crypto.randomUUID()), restore ? '已恢复记忆。' : '已移入回收站。')
}

function toggle() {
  const current = settings.value
  if (!current) return
  void change(async () => {
    settings.value = await saveMemorySettings(current, !current.enabled, crypto.randomUUID())
  }, current.enabled ? '已暂停，原有记忆会保留。' : '已恢复使用记忆。')
}

function selectList(showActive: boolean) {
  active.value = showActive
  removing.value = ''
  query.value = search.value = ''
  filter.value = ''
  notice.value = ''
  clearPatterns()
  void load()
}

function find() {
  removing.value = ''
  query.value = search.value.trim()
  notice.value = ''
  void load()
}

function begin(memory: Memory | null = null, preset?: MemoryDraft) {
  editing.value = memory
  removing.value = ''
  notice.value = ''
  error.value = null
  operation = crypto.randomUUID()
  draft.value = {
    title: memory?.title ?? preset?.title ?? '',
    content: memory?.content ?? preset?.content ?? '',
    kind: memory?.kind ?? preset?.kind ?? 'preference',
    tags: memory?.tags ?? preset?.tags ?? [],
  }
  tagText.value = draft.value.tags.join('，')
  void nextTick(() => titleField.value?.focus())
}

function save() {
  const value = draft.value
  if (!value) return
  const tags = [...new Set(tagText.value.split(/[,，、\n]/).map(t => t.trim()).filter(Boolean))]
  const fields = { ...value, title: value.title.trim(), content: value.content.trim(), tags }
  if (!fields.title || !fields.content) {
    error.value = localFailure('请填写标题和内容。')
    return
  }
  if (tags.length > 10 || tags.some(t => [...t].length > 24)) {
    error.value = localFailure('最多添加 10 个标签，每个不超过 24 个字。')
    return
  }
  void change(async () => {
    if (editing.value) await updateMemory(editing.value, fields, operation)
    else await createMemory(fields, operation)
    search.value = query.value = filter.value = ''
  }, '记忆已保存。')
}

async function suggest() {
  pending.value = true
  clearPatterns()
  notice.value = ''
  error.value = null
  try {
    const result = await getMemorySuggestions()
    suggestions.value = result.items
    patternNote.value = result.reason === 'time_zone' ? '请先在日历中设置时区。'
      : result.reason === 'paused' ? '长期记忆已暂停。'
      : result.items.length ? '这些规律来自最近的任务和专注记录。你可以修改后再保存。'
      : '暂时没有新建议。近 28 个活动日内，同类记录至少需要覆盖 3 天、累计 5 次。'
  } catch (reason) {
    error.value = failure(reason)
  } finally {
    pending.value = false
  }
}

onMounted(() => load())
useSyncRefresh(['memory', 'memory_settings'], () => {
  if (!pending.value) void load()
})
</script>

<template>
  <div class="memory">
    <div class="row">
      <div class="copy">
        <strong>个性化安排</strong>
        <p v-if="!settings">正在读取设置…</p>
        <p v-else-if="enabled">对话、规划和复盘会参考你保存的学习方法、生活习惯和目标。</p>
        <p v-else>已暂停。AI 不再读取或新增长期记忆，你仍可以整理已有内容。</p>
      </div>
      <button v-if="settings" role="switch" type="button" class="switch"
        :aria-checked="enabled" aria-label="使用长期记忆"
        :disabled="pending || !!draft || loading" @click="toggle">
        <span aria-hidden="true" />
      </button>
    </div>
    <button
      v-if="settings" class="expand" type="button" :aria-expanded="open"
      aria-controls="memory-list" :disabled="!!draft || pending"
      @click="open = !open; if (open) selectList(true)"
    >
      <BookOpen :size="18" aria-hidden="true" />
      {{ open ? '收起记忆' : '管理记忆' }}
      <ChevronDown :size="18" :class="{ rotate: open }" aria-hidden="true" />
    </button>
    <div v-if="open" id="memory-list" class="body">
      <form v-if="draft" class="editor" @submit.prevent="save">
        <strong>{{ editing ? '编辑记忆' : '添加记忆' }}</strong>
        <div v-if="!editing" class="actions">
          <button v-for="preset in templates" :key="preset.title" type="button" class="chip"
            :disabled="pending || !!draft.content" @click="begin(null, preset)">
            {{ preset.title }}
          </button>
        </div>
        <label>标题<input ref="titleField" v-model="draft.title" required maxlength="120"></label>
        <label>类型
          <select v-model="draft.kind">
            <option v-for="(label, key) in kindLabels" :key="key" :value="key">{{ label }}</option>
          </select>
        </label>
        <label>内容
          <textarea v-model="draft.content" required maxlength="2000" rows="4"
            :placeholder="hints[draft.title] ?? '写下希望 AI 在安排时间时考虑的具体习惯或限制。'" />
        </label>
        <label>标签（用逗号分隔）<input v-model="tagText" placeholder="英语，晨读"></label>
        <p>仅保存今后需要参考的信息。请勿填写密码、证件号等敏感信息。</p>
        <div class="actions">
          <button type="submit" class="m3-button m3-button--filled" :disabled="pending">
            {{ pending ? '保存中…' : '保存记忆' }}
          </button>
          <button type="button" class="m3-button m3-button--text" :disabled="pending"
            @click="draft = null; error = null; load()">取消</button>
        </div>
      </form>
      <template v-else>
        <div class="actions">
          <button type="button" class="chip" :aria-pressed="active" @click="selectList(true)">已保存</button>
          <button type="button" class="chip" :aria-pressed="!active" @click="selectList(false)">
            <Trash2 :size="15" aria-hidden="true" /> 回收站
          </button>
          <button v-if="active" type="button" class="m3-button m3-button--filled add"
            :disabled="pending" @click="begin()"><Plus :size="16" aria-hidden="true" />添加记忆</button>
        </div>
        <p v-if="active">在对话中说“记住，我习惯早上背单词”可直接保存。AI 提出的记忆需你确认。</p>
        <p v-else>移入回收站后，AI 不再使用这条记忆。30 天内可恢复。</p>
        <div v-if="active && enabled" class="patterns">
          <button class="m3-button m3-button--text" type="button" :disabled="pending" @click="suggest">
            <Sparkles :size="16" aria-hidden="true" />从任务与专注记录发现规律
          </button>
          <p v-if="patternNote" role="status">{{ patternNote }}</p>
          <article v-for="item in suggestions" :key="item.title">
            <strong>{{ item.title }}</strong>
            <div>{{ item.content }}</div>
            <p>{{ item.evidence }}</p>
            <button class="m3-button m3-button--outlined" type="button"
              @click="begin(null, item)">查看并编辑</button>
          </article>
        </div>
        <form class="actions" role="search" @submit.prevent="find">
          <input v-model="search" class="search" type="search" aria-label="搜索记忆"
            maxlength="200" placeholder="搜索标题、内容或标签" @search="find">
          <select v-model="filter" aria-label="筛选记忆类型" @change="find">
            <option value="">全部类型</option>
            <option v-for="(label, key) in kindLabels" :key="key" :value="key">{{ label }}</option>
          </select>
          <button class="m3-button m3-button--outlined" type="submit">搜索</button>
        </form>
        <p v-if="loading" role="status">正在读取记忆…</p>
        <p v-else-if="!error && !items.length">
          {{ query || filter ? '没有匹配的记忆。' : active ? '还没有记忆。可以从一条学习习惯开始。' : '回收站为空。' }}
        </p>
        <article v-for="item in items" :key="item.id">
          <div class="meta">{{ kindLabels[item.kind] }} · {{ source[item.source_type] }}</div>
          <strong>{{ item.title }}</strong>
          <div class="content">{{ item.content }}</div>
          <div class="actions">
            <span v-for="tag in item.tags" :key="tag" class="tag">{{ tag }}</span>
            <span v-if="item.last_used_at" class="meta">
              <Clock :size="13" aria-hidden="true" /> 最近调用 {{ new Date(item.last_used_at).toLocaleDateString() }}
            </span>
          </div>
          <div v-if="removing === item.id" class="actions">
            <span>移入回收站？30 天内可以恢复。</span>
            <button class="m3-button m3-button--text danger" :disabled="pending"
              @click="move(item, false)">确认移入</button>
            <button class="m3-button m3-button--text" :disabled="pending" @click="removing = ''">取消</button>
          </div>
          <div v-else class="actions">
            <template v-if="active">
              <button class="m3-button m3-button--text" :disabled="pending" @click="begin(item)">编辑</button>
              <button class="m3-button m3-button--text danger" :disabled="pending" @click="removing = item.id">删除</button>
            </template>
            <button v-else class="m3-button m3-button--text" :disabled="pending"
              @click="move(item, true)">恢复</button>
          </div>
        </article>
        <button v-if="cursor" class="m3-button m3-button--text" :disabled="loading" @click="load(true)">加载更多</button>
      </template>
    </div>
    <StatusMessage v-if="error" :error="error" :retry-label="draft ? undefined : '刷新'" @retry="load()" />
    <p v-else-if="notice" role="status" class="notice">{{ notice }}</p>
  </div>
</template>

<style scoped>
.memory { color: var(--m3-on-surface); font: 400 14px/1.55 var(--font); overflow-wrap: anywhere; }
.row, .expand, .actions, .chip, .meta { display: flex; gap: 8px; align-items: center; }
.row { padding: 18px 20px; justify-content: space-between; gap: 20px; }
.copy { min-width: 0; }
.switch { flex: 0 0 52px; height: 44px; padding: 6px 0; border: 0; cursor: pointer; background: transparent; }
.switch span { display: flex; align-items: center; padding: 4px; height: 32px;
  background: var(--m3-surface-container-high); border-radius: var(--m3-shape-full);
  box-shadow: inset 0 0 0 2px var(--m3-outline); }
.switch span::before { content: ''; width: 20px; height: 20px; margin: 2px; border-radius: 50%; background: var(--m3-outline); }
.switch[aria-checked=true] span { background: var(--m3-primary); box-shadow: none; justify-content: flex-end; }
.switch[aria-checked=true] span::before { background: var(--m3-on-primary); width: 24px; height: 24px; margin: 0; }
p, .meta { margin: 0; color: var(--m3-on-surface-variant); font-size: 13px; }
.copy p { margin-top: 4px; }
.expand { width: 100%; color: var(--m3-primary); border: 0; border-top: 1px solid var(--m3-outline-variant);
  padding: 14px 20px; background: transparent; font: inherit; cursor: pointer; }
.expand svg:last-child, .add { margin-left: auto; }
.rotate { transform: rotate(180deg); }
.body, .editor, article { display: grid; grid-template-columns: minmax(0, 1fr); gap: 12px; }
.body { padding: 4px 20px 20px; }
.actions { flex-flow: row wrap; }
.chip, .tag { background: transparent; color: var(--m3-on-surface-variant); border: 1px solid var(--m3-outline-variant);
  padding: 6px 12px; border-radius: var(--m3-shape-full); font: inherit; cursor: pointer; }
.chip[aria-pressed=true], .patterns, .tag { background: var(--m3-surface-container); }
.chip[aria-pressed=true] { background: var(--m3-primary-container); color: var(--m3-on-primary-container); border-color: transparent; }
.tag { padding: 2px 9px; font-size: 12px; cursor: default; }
.patterns { padding: 6px 10px; border-radius: var(--m3-shape-md); }
.patterns p { margin: 0 8px 8px; }
article { gap: 6px; padding-top: 16px; border-top: 1px solid var(--m3-outline-variant); }
article button { justify-self: start; }
.content { white-space: pre-wrap; }
.danger { color: var(--m3-error); }
label { display: grid; gap: 4px; }
input, textarea, select { min-width: 0; max-width: 100%; min-height: 44px; font: inherit; padding: 10px;
  color: var(--m3-on-surface); background: var(--m3-surface-container-lowest);
  border: 1px solid var(--m3-outline); border-radius: var(--m3-shape-xs); }
textarea { resize: vertical; }
.search { flex: 1 1 220px; }
.notice { padding: 0 20px 16px; color: var(--m3-primary); }
button:disabled { opacity: .65; cursor: default; }
@media (max-width: 600px) {
  .row, .expand { padding: 14px 16px; }
  .body { padding: 4px 16px 16px; }
  .add { margin-left: 0; }
}
</style>
