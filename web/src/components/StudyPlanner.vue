<script setup lang="ts">
import {computed,onBeforeUnmount,onMounted,ref} from 'vue'
import {api,uploadFormApi} from '../lib/api'
import {createTask} from '../lib/tasks'
import {download} from '../lib/study'
import type {LearningCourse,LearningSource} from '../lib/learning'
defineProps<{courses:LearningCourse[]}>()
type Source={label:string;excerpt:string;locator:string;source_id:string}
type Review={review_status:string;basis_refs:string[]}
type Node=Review&{node_id:string;title:string;description:string;workflow:{action:string;done_when:string;output?:string;inputs?:string[];basis_refs:string[]}[];acceptance_criteria:string[];deliverable_refs:string[];assumptions?:string[]}
type Plan={title:string;project_goal:string;status:string;evidence_sources:Source[];generation:{tasks?:Record<string,string>};profile_claims:(Review&{statement:string})[];deliverables:(Review&{title:string;description:string;deliverable_id:string;parent_id?:string;acceptance_criteria:string[]})[];nodes:Node[];edges:(Review&{source_node_id:string;target_node_id:string;reason:string})[]}
type Detail={id:string;version:number;status:string;plan:Plan;report:{issues:{code:string}[]}}
const base='/learning/projects'
const list=ref<{id:string;title:string;status:string}[]>([]),detail=ref<Detail|null>(null)
const plan=computed(()=>detail.value?.plan)
const files=ref<{title:string;text:string;truncated?:boolean}[]>([])
const query=ref(''),matches=ref<(LearningSource&{course:string})[]>([]),searched=ref(false)
const goal=ref(''),course=ref(''),busy=ref(false),error=ref(''),notice=ref('')
const source=ref(''),target=ref(''),reason=ref(''),json=ref('')
let ticket=0
onBeforeUnmount(()=>ticket++)
async function act(fn:()=>Promise<void>){
  if(busy.value)return
  busy.value=true;error.value='';notice.value=''
  try{await fn()}catch(e){error.value=(e as Error).message}finally{busy.value=false}
}
async function reload(){list.value=(await api<{items:typeof list.value}>(base)).items}
onMounted(()=>act(reload))
async function upload(e:Event){
  const input=e.target as HTMLInputElement
  const selection=Array.from(input.files||[])
  input.value=''
  await act(async()=>{
    for(const file of selection){
      if(files.value.length>=8)throw Error('每次最多添加 8 份参考资料。')
      const body=new FormData();body.append('document',file)
      files.value.push(await uploadFormApi(base+'/file',body,crypto.randomUUID()))
    }
  })
}
async function open(id:string){
  const t=++ticket
  detail.value=null;source.value='';target.value='';reason.value='';json.value=''
  for(let i=0;i<110&&t===ticket;i++){
    const row=await api<Detail>(base+'/'+id)
    if(t!==ticket)return
    if(row.status!=='pending'){
      detail.value=row
      notice.value=row.status==='invalid'?'未获取有效的 AI 计划。可以保留输入，手动编排任务。':''
      return
    }
    notice.value='正在生成项目计划，稍后可从项目列表重新打开。'
    await new Promise(resolve=>setTimeout(resolve,1500))
  }
  notice.value='请稍后从项目列表打开。'
}
function create(use_ai:boolean){
  void act(async()=>{
    const r=await api<{id:string}>(base,{goal:goal.value,course_id:course.value||null,files:files.value.map(({title,text})=>({title,text})),use_ai,operation_id:crypto.randomUUID()})
    goal.value='';files.value=[];await reload();await open(r.id)
  })
}
function add(){
  const p=plan.value!
  const key=crypto.randomUUID().slice(0,8)
  const meta={review_status:'needs_review',basis_refs:['goal']}
  const out=p.deliverables[0]?.deliverable_id||'out-'+key
  if(!p.deliverables.length)p.deliverables.push({...meta,title:p.title,description:'',deliverable_id:out,acceptance_criteria:[]})
  p.nodes.push({...meta,node_id:'T-'+key,title:'',description:'',deliverable_refs:[out],acceptance_criteria:[''],workflow:[{action:'',done_when:'',basis_refs:['goal']}]})
}
function edge(){
  plan.value?.edges.push({source_node_id:source.value,target_node_id:target.value,reason:reason.value,review_status:'needs_review',basis_refs:['goal']})
  source.value='';target.value='';reason.value=''
}
function removeNode(n:Node){
  const p=plan.value!
  p.edges=p.edges.filter(e=>![e.source_node_id,e.target_node_id].includes(n.node_id))
  p.nodes=p.nodes.filter(x=>x!==n)
}
const layers=computed(()=>{
  const p=plan.value,groups:Node[][]=[]
  if(!p)return groups
  let rest=p.nodes.slice()
  while(rest.length){
    const ready=rest.filter(n=>!p.edges.some(e=>e.target_node_id===n.node_id&&rest.some(y=>y.node_id===e.source_node_id)))
    if(!ready.length)break
    groups.push(ready);rest=rest.filter(n=>!ready.includes(n))
  }
  return groups
})
async function save(confirmPlan=false,raw?:Plan){
  const p:Plan=JSON.parse(JSON.stringify(raw||plan.value))
  if(confirmPlan){
    if(!confirm('已核对来源、任务与依赖，确认这份计划？'))return
    for(const x of [...p.nodes,...p.deliverables,...p.edges,...p.profile_claims])x.review_status='user_confirmed'
  }
  p.status=confirmPlan?'confirmed':'draft'
  detail.value=await api<Detail>(base+'/'+detail.value!.id,{expected_version:detail.value!.version,plan:p},'PUT')
  json.value='';notice.value=confirmPlan?'计划已确认。':'已保存草稿。';await reload()
}
function transfer(n:Node){
  void act(async()=>{
    const p=plan.value!,tasks=p.generation.tasks||{}
    const id=tasks[n.node_id]
    if(!id)throw Error('请先确认计划。')
    await createTask(id,{title:n.title.slice(0,200),description:[p.title,n.description,...n.acceptance_criteria].join('\n').slice(0,20000),priority:0,estimated_minutes:null,project_id:null,labels:['学习项目'],links:[],steps:n.workflow.map(x=>({title:x.action.slice(0,300)}))})
    notice.value='已加入待办，重复点击同一任务不会重复添加。'
  })
}
function search(){
  void act(async()=>{matches.value=(await api<{items:typeof matches.value}>('/learning/knowledge?q='+encodeURIComponent(query.value))).items;searched.value=true})
}
function del(){
  if(confirm('删除这个项目计划？已转为待办的任务会保留。'))void act(async()=>{await api(base+'/'+detail.value!.id,undefined,'DELETE');detail.value=null;await reload()})
}
</script>
<template>
<section class="learning-card">
<div class="learning-toolbar"><h2>我的项目</h2><button class="m3-button" :disabled="busy" @click="detail=null;notice='';error=''">新建项目</button></div>
<div class="learning-toolbar"><button class="m3-button m3-button--tonal" v-for="x in list" :key="x.id" :disabled="busy" @click="act(()=>open(x.id))">{{x.title}} · {{x.status==='confirmed'?'已确认':'草稿'}}</button></div>
<p role="status">{{notice}}</p><p class="learning-error" role="alert">{{error}}</p>
<template v-if="!plan">
<label>项目目标与要求<textarea v-model="goal" maxlength="1800" placeholder="写下要交付的成果、已有进度、截止时间或老师反馈"></textarea></label>
<label>参考课程与进度<select v-model="course"><option value="">不关联课程</option><option v-for="c in courses" :key="c.id" :value="c.id">{{c.title}}</option></select></label>
<label>添加任务书或参考材料<input type="file" multiple :disabled="busy" @change="upload"></label>
<details><summary>从我的课程资料中检索</summary>
<label>关键词<input v-model="query" @keydown.enter.prevent="search"></label><button class="m3-button" @click="search" :disabled="busy||!query.trim()">搜索资料</button>
<p v-if="searched&&!matches.length">未找到匹配的原文。</p>
<article v-for="x in matches" :key="x.source_id" class="study-row">{{x.course}} · {{x.title}}<p>{{x.excerpt}}</p>
<button class="m3-button" :disabled="files.length>=8" @click="files.push({title:x.title,text:x.excerpt})">加入参考</button></article></details>
<div v-for="(f,i) in files" :key="i">{{f.title}} {{f.truncated?'（已截取文本）':''}} <button class="m3-button" @click="files.splice(i,1)">移除</button></div>
<p class="learning-note">每份文件提取一个相关片段，最多 600 字。AI 生成会发送目标、所选课程的进度和相关摘录，使用对话额度。手动创建无需模型。</p>
<div class="learning-toolbar"><button class="m3-button m3-button--filled" :disabled="busy||!goal.trim()" @click="create(true)">AI 生成计划</button>
<button class="m3-button" :disabled="busy||!goal.trim()" @click="create(false)">手动创建</button></div>
</template>
</section>
<template v-if="plan && detail">
<section class="learning-card" @input="plan.status='draft'">
<label>项目名称<input v-model="plan.title"></label><p>{{plan.project_goal}}</p>
<details><summary>材料与引用（{{plan.evidence_sources.length}}）</summary><article v-for="s in plan.evidence_sources" :key="s.source_id">
<strong>{{s.label}} · {{s.source_id}}</strong> {{s.locator}}<p>{{s.excerpt}}</p></article></details>
<p v-for="c in plan.profile_claims" :key="c.statement">待核对 · {{c.statement}}（{{c.basis_refs.join('、')}}）</p>
<h2>交付物</h2>
<article v-for="d in plan.deliverables" :key="d.deliverable_id">
<label>{{d.parent_id?d.parent_id+' → ':''}}{{d.deliverable_id}}<input v-model="d.title"></label>{{d.description}} {{d.acceptance_criteria.join(' · ')}}
</article>
<h2>任务依赖图</h2>
<p v-if="!plan.nodes.length">先添加任务，再设置先后关系。</p>
<div class="dag-grid"><div v-for="(group,i) in layers" :key="i"><strong>第 {{i+1}} 阶段</strong><div class="dag-task" v-for="n in group" :key="n.node_id">{{n.title||'未命名任务'}}<small v-for="e in plan.edges.filter(x=>x.target_node_id===n.node_id)" :key="e.source_node_id">← {{plan.nodes.find(x=>x.node_id===e.source_node_id)?.title}}</small></div></div></div>
<p role="alert" v-if="layers.flat().length!==plan.nodes.length">任务依赖形成循环，请移除冲突的连线。</p>
<div v-for="(e,i) in plan.edges" :key="i">{{plan.nodes.find(n=>n.node_id===e.source_node_id)?.title}} → {{plan.nodes.find(n=>n.node_id===e.target_node_id)?.title}} · {{e.reason}} <button class="m3-button" @click="plan.edges.splice(i,1);plan.status='draft'">移除依赖</button></div>
<article class="study-row" v-for="(n,i) in plan.nodes" :key="n.node_id">
<label>任务 {{i+1}}<input v-model="n.title" maxlength="200"></label><p>{{n.description}}</p>
<p class="learning-note">对应 {{n.deliverable_refs.join('、')}} · 依据 {{n.basis_refs.join('、')}}</p>
<p v-for="a in n.assumptions" :key="a">假设 · {{a}}</p>
<div v-for="(step,j) in n.workflow" :key="j" class="learning-toolbar"><label>步骤 {{j+1}}<input v-model="step.action"></label><label>完成条件<input v-model="step.done_when"></label><p v-if="step.output">{{step.output}}</p></div>
<label v-for="(_,j) in n.acceptance_criteria" :key="j">验收标准<input v-model="n.acceptance_criteria[j]"></label>
<button class="m3-button" @click="removeNode(n);plan.status='draft'">移除任务</button>
<button class="m3-button" v-if="plan.status==='confirmed'" :disabled="busy" @click="transfer(n)">加入待办</button>
</article>
<button class="m3-button m3-button--tonal" @click="add();plan.status='draft'">添加任务</button>
<div v-if="plan.nodes.length>1" class="learning-toolbar">
<label>前置任务<select v-model="source"><option v-for="n in plan.nodes" :key="n.node_id" :value="n.node_id">{{n.title}}</option></select></label>
<label>后续任务<select v-model="target"><option v-for="n in plan.nodes" :key="n.node_id" :value="n.node_id">{{n.title}}</option></select></label>
<label>依赖原因<input v-model="reason"></label>
<button class="m3-button" :disabled="!source||!target||source===target||!reason.trim()" @click="edge();plan.status='draft'">添加依赖</button></div>
<details @toggle="json=JSON.stringify(plan,null,2)"><summary>高级编辑与校验</summary>
<p v-for="(v,i) in detail.report.issues" :key="i">{{v}}</p><textarea v-model="json" rows="12" aria-label="计划 JSON"></textarea>
<button class="m3-button" @click="act(()=>save(false,JSON.parse(json)))">保存 JSON 草稿</button></details>
<div class="learning-toolbar"><button class="m3-button" :disabled="busy" @click="act(()=>save())">保存草稿</button>
<button class="m3-button m3-button--filled" :disabled="busy||!plan.nodes.length||layers.flat().length!==plan.nodes.length" @click="act(()=>save(true))">确认计划</button>
<button class="m3-button" @click="download('项目计划.json',JSON.stringify(plan,null,2),'application/json')">导出 JSON</button>
<button class="m3-button" :disabled="busy" @click="del">删除项目</button></div>
<p role="status">{{notice}}</p><p role="alert" class="learning-error">{{error}}</p>
</section>
</template>
</template>
