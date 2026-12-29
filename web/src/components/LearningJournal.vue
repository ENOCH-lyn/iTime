<script setup lang="ts">
import {ref,computed,onBeforeUnmount,watch} from 'vue'
import {api} from '../lib/api'
import type {LearningCourse} from '../lib/learning'
import {type Log,dateText,stats,download} from '../lib/study'
const props=defineProps<{courses:LearningCourse[];logs:Log[];selected:string}>()
const emit=defineEmits<{change:[string];refresh:[]}>()
const kinds=['上课','自学','复习','实验','练习','其他']
const title=(id:string)=>props.courses.find(c=>c.id===id)?.title||''
const course=computed(()=>props.courses.find(x=>x.id===props.selected))
const rows=computed(()=>props.logs.filter(x=>!props.selected||x.course_id===props.selected))
const summary=computed(()=>stats(rows.value))
const search=ref(''),day=ref(''),kind=ref(''),issues=ref(false)
function local(d=new Date()){return new Date(+d-d.getTimezoneOffset()*60000).toISOString().slice(0,16)}
const filtered=computed(()=>rows.value.filter(x=>(!day.value||local(new Date(x.studied_at)).startsWith(day.value))
  &&(!kind.value||x.kind===kind.value)&&(!issues.value||x.difficulty&&!x.resolved)
  &&[title(x.course_id),x.progress,x.difficulty,x.notes,x.next_step,x.material].join(' ').toLowerCase().includes(search.value.trim().toLowerCase())))
function fresh(){return {progress:'',kind:'自学',studied_at:local(),minutes:null as number|null,mastery:'',notes:'',difficulty:'',next_step:'',material:'',resolved:false}}
const form=ref(fresh()),editing=ref<Log|null>(null),busy=ref(false),note=ref(''),error=ref(''),more=ref(false)
let ticket=0
function reset(){
  ticket++;busy.value=false;form.value=fresh();editing.value=null;more.value=false;error.value=''
}
watch(()=>props.selected,()=>{reset();note.value='';kind.value='';day.value='';search.value='';issues.value=false})
onBeforeUnmount(()=>ticket++)
function edit(x:Log){
  if(props.selected!==x.course_id){emit('change',x.course_id)}
  window.setTimeout(()=>{
    if(props.selected!==x.course_id)return
    reset();editing.value=x;more.value=true
    const {progress,kind,mastery,notes,difficulty,next_step,material}=x
    form.value={progress,kind,mastery,notes,difficulty,next_step,material,resolved:!!x.resolved,studied_at:local(new Date(x.studied_at)),minutes:x.seconds==null?null:Math.round(x.seconds/60)}
    document.getElementById('journal-progress')?.focus()
  },0)
}
async function save(){
  if(!props.selected||busy.value)return
  busy.value=true;error.value='';note.value=''
  try{
    const old=editing.value
    const {minutes,studied_at,...detail}=form.value
    const seconds=old?.seconds!=null&&Math.round(old.seconds/60)===minutes?old.seconds:minutes?minutes*60:null
    await api('/learning/courses/'+props.selected+'/logs'+(old?'/'+old.id:''),{
      ...detail,operation_id:crypto.randomUUID(),studied_at:old&&local(new Date(old.studied_at))===studied_at?old.studied_at:new Date(studied_at).toISOString(),
      seconds,...(old?{expected_version:old.version}:{})
    },old?'PATCH':'POST')
    reset();note.value='日志已保存。';emit('refresh')
  }catch(e){error.value=(e as Error).message}finally{busy.value=false}
}
async function remove(x:Log){
  if(!confirm('删除这条学习日志？独立的专注记录和推荐反馈会保留。'))return
  busy.value=true
  try{await api('/learning/courses/'+x.course_id+'/logs/'+x.id+'?expected_version='+x.version,undefined,'DELETE');reset();emit('refresh')}
  catch(e){error.value=(e as Error).message}finally{busy.value=false}
}
async function parse(){
  busy.value=true;error.value='';note.value='正在整理，生成后请核对再保存。'
  const current=++ticket
  try{
    const {id}=await api<{id:string}>('/learning/log-drafts',{operation_id:crypto.randomUUID(),course_id:props.selected,text:form.value.progress})
    for(let i=0;i<90&&current===ticket;i++){
      await new Promise(resolve=>setTimeout(resolve,1500))
      if(current!==ticket)return
      const r=await api<{status:string;draft:Partial<ReturnType<typeof fresh>>}>('/learning/log-drafts/'+id)
      if(current!==ticket)return
      if(r.status==='complete'&&r.draft.progress){
        if(!kinds.includes(r.draft.kind||''))delete r.draft.kind
        form.value={...form.value,...r.draft};more.value=true;note.value='已整理，请核对时间和进度后保存。';return
      }
      if(!['queued','running'].includes(r.status))break
    }
    throw new Error('未能整理，原文已保留，可以直接保存。')
  }catch(e){if(current===ticket){note.value='';error.value=(e as Error).message}}finally{if(current===ticket)busy.value=false}
}
function exportLog(csv:boolean){
  const data=filtered.value.map(x=>[title(x.course_id),dateText(x.studied_at),x.kind,x.progress,x.mastery,x.seconds==null?'':String(Math.round(x.seconds/60)),x.notes,x.difficulty,x.resolved?'已解决':'',x.next_step,x.material])
  const labels=['课程','时间','类型','进度','掌握程度','分钟','笔记','问题','状态','下次继续','资料']
  if(csv)download('学习日志.csv','\ufeff'+[labels,...data].map(row=>row.map(v=>'"'+String(v||'').replace(/^(\s*[=+@-])/,"'$1").replace(/"/g,'""')+'"').join(',')).join('\r\n'),'text/csv')
  else download('学习日志.md',data.map(row=>row.map((v,i)=>v?labels[i]+' · '+v:'').filter(Boolean).join('  \n')).join('\n\n---\n\n'))
}
</script>
<template>
<section class="learning-card">
<label>查看课程<select :disabled="busy" :value="selected" @change="emit('change',($event.target as HTMLSelectElement).value)">
<option value="">全部课程</option><option v-for="c in courses" :key="c.id" :value="c.id">{{c.title}}</option></select></label>
<p>{{rows.length}} 条日志 · 已记录 {{summary.minutes}} 分钟 · {{summary.issues}} 个待解决问题</p>
<template v-if="course">
<div class="study-stats"><div>课堂进度<strong>{{summary.classroom||'尚未记录'}}</strong></div><div>个人进度<strong>{{summary.personal||'尚未记录'}}</strong></div><div>最近自评已掌握<strong>{{summary.mastered||'尚未记录'}}</strong></div></div>
<p v-if="rows[0]?.next_step">上次计划 · {{rows[0].next_step}}</p>
<form @submit.prevent="save">
<h2>{{editing?'编辑日志':'快速记录'}}</h2>
<label>学到哪里了？<textarea id="journal-progress" v-model="form.progress" required :disabled="busy" maxlength="1500" placeholder="例如，第二章 2.3 第 36 页，例题 4 还没弄懂"></textarea></label>
<div class="learning-toolbar">
<label>学习时间<input type="datetime-local" v-model="form.studied_at" required></label>
<label>学习类型<select v-model="form.kind"><option v-for="k in kinds" :key="k">{{k}}</option></select></label>
<label>时长（分钟）<input type="number" min="0" max="1440" v-model.number="form.minutes" placeholder="选填"></label>
</div>
<label>下次从哪里继续<input v-model="form.next_step" maxlength="1500" placeholder="选填"></label>
<details :open="more" @toggle="more=($event.target as HTMLDetailsElement).open"><summary>掌握情况、困难与笔记</summary>
<label>自评<select v-model="form.mastery"><option value="">暂不评价</option><option v-for="v in ['没理解','部分理解','基本理解','已掌握']" :key="v">{{v}}</option></select></label>
<label>遇到的困难<input v-model="form.difficulty" maxlength="1500"></label>
<label class="study-check" v-if="form.difficulty"><input type="checkbox" v-model="form.resolved">已经解决</label>
<label>笔记<textarea v-model="form.notes" maxlength="2000"></textarea></label>
<label>关联资料<input list="course-files" v-model="form.material" maxlength="300"></label>
<datalist id="course-files"><option v-for="m in course.materials" :key="m.id" :value="m.title"/></datalist></details>
<div class="learning-toolbar"><button class="m3-button m3-button--filled" :disabled="busy||!form.progress.trim()">保存日志</button>
<button class="m3-button" type="button" :disabled="busy||!form.progress.trim()" @click="parse">用 AI 整理这句话</button>
<button type="button" class="m3-button" @click="reset">{{editing?'取消编辑':'清空'}}</button></div>
<p class="learning-note">直接保存无需 AI。选择 AI 整理会将这句话发给已配置的模型，使用对话额度，核对后再保存。</p>
</form></template>
<p v-else>选择具体课程即可快速记录。</p>
<p role="status">{{note}}</p><p role="alert" class="learning-error">{{error}}</p>
</section>
<section class="learning-card">
<h2>学习时间线</h2>
<div class="learning-toolbar"><label>搜索章节或笔记<input type="search" v-model="search"></label><label>按日期<input type="date" v-model="day"></label>
<label>筛选类型<select v-model="kind"><option value="">全部类型</option><option v-for="k in kinds" :key="k">{{k}}</option></select></label></div>
<div class="learning-toolbar"><label class="study-check"><input v-model="issues" type="checkbox">仅待解决</label>
<button class="m3-button" @click="exportLog(false)">导出 Markdown</button><button class="m3-button" @click="exportLog(true)">导出 CSV</button></div>
<p v-if="!filtered.length">没有匹配的日志。</p>
<article class="study-row" v-for="x in filtered" :key="x.id">
<span class="learning-note">{{dateText(x.studied_at)}} · {{title(x.course_id)}} · {{x.kind}} {{x.seconds!=null?'· '+Math.round(x.seconds/60)+' 分钟':''}} {{x.mastery}}</span>
<h3>{{x.progress}}</h3><p v-if="x.notes">{{x.notes}}</p><p v-if="x.material">资料 · {{x.material}}</p>
<p v-if="x.difficulty">{{x.resolved?'已解决':'待解决'}} · {{x.difficulty}}</p><p v-if="x.next_step">下次继续 · {{x.next_step}}</p>
<button class="m3-button" :disabled="busy" @click="edit(x)">编辑日志</button><button class="m3-button" :disabled="busy" @click="remove(x)">删除日志</button>
</article></section>
</template>
