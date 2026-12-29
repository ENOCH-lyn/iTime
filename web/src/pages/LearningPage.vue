<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AppShell from '../shell/AppShell.vue'
import { useAppShell } from '../shell/useAppShell'
import { identity, refreshSession } from '../lib/auth'
import { api } from '../lib/api'
import { getFocusSession, transitionFocus, type FocusSession } from '../lib/execution'
import {
  getRun, listCourses, listLearningHistory, uploadMaterial,
  type LearningCourse, type LearningRun,
} from '../lib/learning'
import '../learning.css'
import LearningJournal from '../components/LearningJournal.vue'
import LearningCoursePicker from '../components/LearningCoursePicker.vue'
import StudyPlanner from '../components/StudyPlanner.vue'
import {getLogs,dateText,type Log} from '../lib/study'

const router = useRouter()
const route = useRoute()
const { pendingLogout, logout } = useAppShell()
const courses = ref<LearningCourse[]>([])
const selected = ref('')
const logs=ref<Log[]>([])
const picker=ref(route.query.pick==='1')
const progress=ref(''),nextStep=ref('')
const recent=(id:string)=>logs.value.find(x=>x.course_id===id)
async function linked(id:string){
  picker.value=false;selected.value=id
  await router.replace('/learning/home')
  await refresh()
  await choose()
  notice.value='已关联课表。可以直接记录进度，或上传课程资料。'
}
async function reloadLogs(){
  try{await refresh();await choose()}catch(e){report(e)}
}
function journalCourse(id:string){
  selected.value=id
  void router.replace({path:'/learning/journal',query:{course:id||'all'}})
  void choose()
}
const course = computed(() => courses.value.find(c => c.id === selected.value))
const minutes = ref(25)
const attention = ref('normal')
const question = ref('')
const error = ref('')
const notice = ref('')
const busy = ref(false)
const loading = ref(true)
const editor = ref(false)
const editing = ref(false)
const title = ref('')
const subject = ref('')
const goal = ref('')
const description = ref('')
const run = ref<LearningRun | null>(null)
const history = ref<LearningRun[]>([])
const focus = ref<FocusSession | null>(null)
const reflection = ref('')
let pollTimer = 0
let generation = 0
let alive = true
let recommendationOp = ''
let recommendationFingerprint = ''
const terminal = new Set(['complete', 'invalid', 'failed', 'timed_out', 'cancelled', 'expired'])
const page = computed(() => route.path.split('/').filter(Boolean)[1] || 'home')
const pageTitles: Record<string, string> = {
  home: '学习首页', journal:'学习日志', study: '课程学习', project: '项目计划', library: '资料与记录',
}
const pageTitle = computed(() => pageTitles[page.value] || '个性化学习推荐')
const rec = computed(() => run.value?.recommendation)
const elapsed = computed(() => focus.value
  ? Math.floor(focus.value.elapsed_seconds / 60) + ' 分钟' : '')
function report(e: unknown) { error.value = e instanceof Error ? e.message : '操作失败，请重试。' }
function replaceCourse(c: LearningCourse) {
  const index = courses.value.findIndex(x => x.id === c.id)
  if (index < 0) courses.value.push(c)
  else courses.value[index] = c
}
async function refresh() {
  const [courseData,logData]=await Promise.all([listCourses(),getLogs()])
  courses.value=courseData.items;logs.value=logData.items
  if(!selected.value && route.query.course!=='all') selected.value = courses.value[0]?.id || ''
}
async function choose() {
  generation++
  window.clearTimeout(pollTimer)
  run.value = null; focus.value = null; history.value = []; reflection.value = '';progress.value='';nextStep.value='';question.value=''
  const id = selected.value, ticket = generation
  if (!id) return
  try {
    const result = await listLearningHistory(id)
    if (!alive || ticket !== generation) return
    history.value = result.items
    run.value = history.value[0] || null
    if (run.value) void poll(ticket)
  } catch (e) { report(e) }
}
function openCourse(id: string, destination: 'study' | 'library' | 'journal' = 'study') {
  void router.push({ path: '/learning/' + destination, query: { course: id } })
}
async function poll(ticket: number) {
  const id = run.value?.id
  if (!id || !alive || ticket !== generation) return
  try {
    const result = await getRun(id)
    if (!alive || ticket !== generation) return
    run.value = result
    if (result.focus_id) focus.value = (await getFocusSession(result.focus_id)).focus
    if (!terminal.has(result.status) || focus.value?.status === 'running') {
      pollTimer = window.setTimeout(() => void poll(ticket), 2500)
    }
  } catch (e) { if (alive && ticket === generation) report(e) }
}
function openEditor(edit: boolean) {
  editing.value = edit; editor.value = true
  title.value = edit ? course.value?.title || '' : ''
  subject.value = edit ? course.value?.subject || '' : ''
  goal.value = edit ? course.value?.goal || '' : ''
  description.value = edit ? course.value?.description || '' : ''
}
async function save() {
  busy.value = true; error.value = ''
  try {
    const wasEditing = editing.value
    const original = course.value
    const result = await api<LearningCourse>(
      '/learning/courses' + (editing.value && original ? '/' + original.id : ''),
      { operation_id: crypto.randomUUID(), title: title.value, subject: subject.value,
        goal: goal.value, description: description.value,
        ...(editing.value && original ? { expected_version: original.version } : {}) },
      editing.value ? 'PATCH' : 'POST',
    )
    replaceCourse(result); selected.value = result.id; editor.value = false
    await choose()
    if (!wasEditing) await router.push({ path: '/learning/study', query: { course: result.id } })
  } catch (e) { report(e) } finally { busy.value = false }
}
async function upload(event: Event) {
  const input = event.target as HTMLInputElement
  if (!input.files?.length || !course.value) return
  busy.value = true; error.value = ''; notice.value = ''
  try {
    for (const file of Array.from(input.files)) {
      if (!course.value) break
      const c = await uploadMaterial(course.value, file)
      replaceCourse(c)
      notice.value += file.name + ' 已导入。'
    }
  } catch (e) { report(e) } finally { input.value = ''; busy.value = false }
}
async function removeMaterial(id: string) {
  if (!course.value || !window.confirm('从当前课程移除这份资料？已有推荐保留其引用快照。')) return
  busy.value = true; error.value = ''
  try {
    replaceCourse(await api<LearningCourse>(
      '/learning/courses/' + course.value.id + '/materials/' + id +
      '?expected_version=' + course.value.version, undefined, 'DELETE'))
  } catch (e) { report(e) } finally { busy.value = false }
}
async function recommend() {
  if (!course.value) return
  busy.value = true; error.value = ''
  const ticket = ++generation
  window.clearTimeout(pollTimer)
  const body = { expected_version: course.value.version, minutes: minutes.value,
    attention: attention.value, question: question.value }
  const fingerprint = JSON.stringify([course.value.id, body])
  if (fingerprint !== recommendationFingerprint) {
    recommendationOp = crypto.randomUUID(); recommendationFingerprint = fingerprint
  }
  try {
    run.value = await api<LearningRun>('/learning/courses/' + course.value.id + '/recommend',
      { ...body, operation_id: recommendationOp }, 'POST', 30000)
    recommendationOp = ''; recommendationFingerprint = ''
    focus.value = null; reflection.value = ''
    void poll(ticket)
  } catch (e) { report(e) } finally { busy.value = false }
}
async function start() {
  if (!run.value) return
  busy.value = true; error.value = ''
  try {
    await api('/learning/runs/' + run.value.id + '/start', { operation_id: crypto.randomUUID() })
    void poll(generation)
  } catch (e) { report(e) } finally { busy.value = false }
}
async function timer(action: 'pause' | 'resume' | 'finish') {
  if (!focus.value) return
  busy.value = true; error.value = ''
  try {
    focus.value = (await transitionFocus(focus.value, crypto.randomUUID(), action)).focus
    if (action === 'resume') void poll(generation)
  } catch (e) { report(e) } finally { busy.value = false }
}
async function feedback(outcome: string) {
  if (!run.value || !course.value) return
  busy.value = true; error.value = ''
  try {
    await api('/learning/runs/' + run.value.id + '/feedback',
      { operation_id: crypto.randomUUID(), outcome, reflection: reflection.value,progress:progress.value,next_step:nextStep.value })
    await refresh()
    await choose()
    notice.value = '已记录。本次结果和困难将用于下一次推荐。'
  } catch (e) { report(e) } finally { busy.value = false }
}
async function exportCourse() {
  if (!course.value) return
  try {
    const result = await api('/learning/courses/' + course.value.id + '/export')
    const url = URL.createObjectURL(new Blob([JSON.stringify(result, null, 2)], { type: 'application/json' }))
    const link = document.createElement('a'); link.href = url; link.download = 'learning-course.json'; link.click()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
  } catch (e) { report(e) }
}
onMounted(async () => {
  document.title = pageTitle.value + ' · iTime'
  await refreshSession()
  if (!identity.value) { await router.replace('/login'); return }
  try {
    await refresh()
    const courseId = typeof route.query.course === 'string' ? route.query.course : ''
    if (courseId && courses.value.some(item => item.id === courseId)) selected.value = courseId
    if (selected.value) await choose()
  } catch (e) { report(e) }
  finally { loading.value = false }
})
watch(() => route.fullPath, async () => {
  document.title=pageTitle.value+' · iTime'
  editor.value=false;notice.value='';error.value=''
  if(route.query.pick==='1')picker.value=true
  if(route.query.course==='all'){selected.value='';await choose()}
  else if(!selected.value && !route.query.course && courses.value.length){selected.value=courses.value[0].id;await choose()}
  const courseId = typeof route.query.course === 'string' ? route.query.course : ''
  if (courseId && courses.value.some(item => item.id === courseId) && selected.value !== courseId) {
    selected.value = courseId
    await choose()
  }
})
onBeforeUnmount(() => { alive = false; generation++; window.clearTimeout(pollTimer) })
</script>

<template>
  <AppShell current="learning" :title="pageTitle" :pending-logout="pendingLogout" @logout="logout">
    <main class="learning-page">
      <nav class="learning-sections" aria-label="个性化学习功能">
        <RouterLink to="/learning/home" :aria-current="page === 'home' ? 'page' : undefined">首页</RouterLink>
        <RouterLink to="/learning/study" :aria-current="page === 'study' ? 'page' : undefined">课程学习</RouterLink>
        <RouterLink :to="{path:'/learning/journal',query:{course:selected||'all'}}" :aria-current="page==='journal'?'page':undefined">学习日志</RouterLink>
        <RouterLink to="/learning/project" :aria-current="page === 'project' ? 'page' : undefined">项目计划</RouterLink>
        <RouterLink to="/learning/library" :aria-current="page === 'library' ? 'page' : undefined">资料与记录</RouterLink>
      </nav>
      <p class="learning-lead" v-if="page === 'home'">选择一门课程继续，或新建课程后上传资料。</p>
      <p class="learning-lead" v-else-if="page === 'study'">告诉系统这次想解决什么、你有多少时间，直接查看下一步建议。</p>
      <p class="learning-lead" v-else-if="page === 'project'">把大作业、论文或项目想法整理成交付物和可执行任务。</p>
      <p class="learning-lead" v-else-if="page==='journal'">随手记下学到哪里，下次从这里继续。</p>
      <p class="learning-lead" v-else>集中管理课程材料，查看完成情况和之前留下的学习证据。</p>
      <p v-if="error" class="learning-error" role="alert">{{ error }}</p>
      <p v-if="notice" role="status">{{ notice }}</p>
      <p v-if="loading" role="status">正在加载课程…</p>
      <section v-if="page === 'home'" class="learning-card">
        <div class="learning-toolbar">
          <h2>我的课程</h2>
          <button class="m3-button m3-button--tonal" @click="picker=!picker">从课表添加</button>
          <button class="m3-button m3-button--filled" :disabled="busy" @click="openEditor(false)">添加课程</button>
        </div>
        <LearningCoursePicker v-if="picker&&!loading" :courses="courses" @close="picker=false" @done="linked"/>
        <p v-if="!courses.length && !editor&&!picker">还没有课程。添加课程目标后，上传讲义或练习即可开始。</p>
        <article v-for="c in courses" :key="c.id" class="learning-course-row">
          <div><h3>{{ c.title }}</h3><p>{{ c.goal }}</p><p class="learning-note">{{ c.materials.length }} 份资料 · {{ logs.filter(x=>x.course_id===c.id).length }} 条日志</p>
          <p v-if="recent(c.id)">{{dateText(recent(c.id)!.studied_at)}} · {{recent(c.id)!.progress}}</p>
          <p v-if="recent(c.id)?.next_step">下次继续 · {{recent(c.id)?.next_step}}</p></div>
          <div class="learning-toolbar"><button class="m3-button m3-button--filled" @click="openCourse(c.id)">继续学习</button><button class="m3-button" @click="openCourse(c.id,'journal')">记录进度</button><button class="m3-button" @click="openCourse(c.id, 'library')">查看资料与记录</button></div>
        </article>
      </section>
      <section v-if="editor && (page === 'home' || page === 'study')" class="learning-card">
        <h2>{{ editing ? '修改课程' : '新建课程' }}</h2>
        <form class="learning-editor" @submit.prevent="save">
          <label>课程名称<input v-model="title" required maxlength="120" placeholder="例如，大学英语六级"></label>
          <label>学科<input v-model="subject" required maxlength="80" placeholder="例如，英语"></label>
          <label>这门课的目标<textarea v-model="goal" required maxlength="1500" placeholder="例如，提高长篇阅读定位速度"></textarea></label>
          <label>我的情况（可选）<textarea v-model="description" maxlength="1500" placeholder="遇到的困难、已有基础或学习习惯"></textarea></label>
          <div class="learning-toolbar"><button class="m3-button m3-button--filled" :disabled="busy">{{ editing ? '保存修改' : '创建课程' }}</button>
            <button type="button" class="m3-button" @click="editor = false">取消</button></div>
        </form>
      </section>
      <section v-if="page === 'study'" class="learning-card">
        <div class="learning-toolbar">
          <label>当前课程
            <select v-model="selected" :disabled="busy" @change="choose">
              <option value="" disabled>选择课程</option>
              <option v-for="c in courses" :key="c.id" :value="c.id">{{ c.title }}</option>
            </select>
          </label>
          <button class="m3-button m3-button--tonal" :disabled="busy" @click="openEditor(false)">新建课程</button>
        </div>
        <p v-if="!course && !editor && !loading">先添加一门课程，再上传手头的资料。</p>
      </section>
      <LearningJournal v-if="page==='journal'&&!loading" :selected="selected" :courses="courses" :logs="logs" @change="journalCourse" @refresh="reloadLogs"/>
      <StudyPlanner v-if="page==='project'&&!loading" :courses="courses"/>
      <template v-if="course && page === 'study'">
        <section class="learning-card">
          <h2>{{ course.title }}</h2><p>{{ course.goal }}</p>
          <p v-if="recent(course.id)">上次进度 · {{recent(course.id)?.progress}}</p>
          <p v-if="recent(course.id)?.next_step">下次继续 · {{recent(course.id)?.next_step}}</p>
          <button class="m3-button m3-button--tonal" @click="openCourse(course.id,'journal')">记录进度</button>
          <button class="m3-button" @click="openCourse(course.id,'library')">上传或查看资料</button>
          <div class="learning-toolbar">
            <label>现在有多少时间
              <select v-model.number="minutes"><option :value="10">10 分钟</option><option :value="25">25 分钟</option><option :value="45">45 分钟</option><option :value="60">60 分钟</option></select>
            </label>
            <label>当前精力
              <select v-model="attention" aria-label="当前精力"><option value="low">比较累</option><option value="normal">一般</option><option value="high">充足</option></select>
            </label>
          </div>
          <label>这次想解决的问题（可选）<input v-model="question" maxlength="1000" placeholder="留空则围绕课程目标推荐"></label>
          <button class="m3-button m3-button--filled" :disabled="busy || !course.materials.length || (run && !terminal.has(run.status)) || !!focus && ['running','paused'].includes(focus.status)"
            @click="recommend">{{ run && !terminal.has(run.status) ? '正在生成…' : '推荐下一步' }}</button>
          <p class="learning-note">生成会使用当前课程资料、近期日志、未解决问题与反馈，并调用管理员配置的 AI，按现有额度计费。</p>
        </section>
        <section v-if="run" class="learning-card" aria-label="学习建议">
          <p v-if="run.error" role="alert">{{ run.error }}</p>
          <template v-if="rec">
            <h2>{{ rec.title }}</h2><p>{{ rec.reason }}</p>
            <ol><li v-for="step in rec.steps" :key="step">{{ step }}</li></ol>
            <p><strong>完成标准</strong> {{ rec.done_when }}</p>
            <details><summary>查看推荐依据与原文</summary>
              <blockquote>{{ rec.quote }}</blockquote>
              <article v-for="s in run.sources" :key="s.source_id">
                <h3>{{ s.title }}</h3><p class="learning-note">{{ s.locator }}</p><pre>{{ s.excerpt }}</pre>
              </article>
              <p class="learning-note">已检查引文存在，仍需判断建议是否适合自己。</p>
            </details>
            <button v-if="!run.focus_id && !run.feedback" class="m3-button m3-button--filled" :disabled="busy" @click="start">开始学习 · {{ rec.minutes }} 分钟</button>
            <div v-if="focus" class="learning-toolbar">
              <strong>已投入 {{ elapsed }}</strong>
              <button v-if="focus.status === 'running'" class="m3-button" :disabled="busy" @click="timer('pause')">暂停</button>
              <button v-if="focus.status === 'paused'" class="m3-button" :disabled="busy" @click="timer('resume')">继续</button>
              <button v-if="['running','paused'].includes(focus.status)" class="m3-button" :disabled="busy" @click="timer('finish')">结束计时</button>
            </div>
            <div v-if="!run.feedback && (!focus || ['finished','abandoned'].includes(focus.status))">
              <label>这次学到哪里（可选）<input v-model="progress" maxlength="1500"></label>
              <label>下次继续（可选）<input v-model="nextStep" maxlength="1500"></label>
              <label>遇到什么困难或留下了什么成果（可选）<textarea v-model="reflection" maxlength="1500"></textarea></label>
              <div class="learning-toolbar">
                <button class="m3-button m3-button--tonal" :disabled="busy" @click="feedback('completed')">已完成</button>
                <button class="m3-button" :disabled="busy" @click="feedback('partial')">完成一部分</button>
                <button class="m3-button" :disabled="busy" @click="feedback('blocked')">卡住了</button>
              </div>
            </div>
            <p v-if="run.feedback">本次反馈已保存。</p>
          </template>
        </section>
      </template>
      <template v-if="course && page === 'library'">
        <section class="learning-card">
          <div class="learning-toolbar"><h2>{{ course.title }} · 资料</h2><button class="m3-button" @click="openEditor(true)">修改课程目标</button></div>
          <p>支持 PDF、DOCX、TXT、MD、CSV 和图片。每份最多 10 MB，提取文本前 12000 字参与学习推荐。请保留原始文件。</p>
          <label>上传学习资料<input type="file" multiple :disabled="busy" accept=".pdf,.docx,.txt,.md,.csv,.png,.jpg,.jpeg,.webp" @change="upload"></label>
          <ul><li v-for="m in course.materials" :key="m.id">{{ m.title }} · {{ m.characters }} 字
            <strong v-if="m.truncated">（已截断）</strong>
            <button class="m3-button" :disabled="busy" @click="removeMaterial(m.id)">移除</button>
          </li></ul>
          <button class="m3-button" @click="exportCourse">导出课程与学习证据</button>
        </section>
        <section class="learning-card">
          <h2>学习记录与画像依据</h2>
          <p>共 {{ course.profile.sessions }} 次反馈，完成 {{ course.profile.completed }} 次，部分完成 {{ course.profile.partial }} 次，卡住 {{ course.profile.blocked }} 次。</p>
          <p>{{ course.profile.mastery }}</p>
          <ul><li v-for="(e, index) in course.evidence" :key="index">{{ e.title }} — {{ e.reflection || e.outcome }}
            <span v-if="e.actual_seconds != null"> · {{ Math.round(e.actual_seconds / 60) }} 分钟</span>
          </li></ul>
        </section>
      </template>
      <section v-if="page === 'library' && !course && !loading" class="learning-card"><h2>先选择一门课程</h2><p>课程资料和记录按课程分别保存。</p><button class="m3-button m3-button--filled" @click="router.push('/learning/home')">去首页选择课程</button></section>
    </main>
  </AppShell>
</template>
