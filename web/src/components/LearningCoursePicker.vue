<script setup lang="ts">
import {computed,onMounted,ref} from 'vue'
import {api} from '../lib/api'
import type {LearningCourse} from '../lib/learning'

type Slot={id:string;term:string;term_id:string;title:string;teacher:string;weekdays:number[];weeks:number[];location:string;time:string;course_id:string|null}
const props=defineProps<{courses:LearningCourse[]}>()
const emit=defineEmits<{done:[string];close:[]}>()
const slots=ref<Slot[]>([]), term=ref(''), selected=ref<string[]>([]), split=ref<string[]>([])
const targets=ref<Record<string,string>>({})
const busy=ref(false),error=ref('')
const terms=computed(()=>new Map(slots.value.map(s=>[s.term_id,s.term])))
const current=computed(()=>slots.value.filter(x=>x.term_id===term.value))
const groups=computed(()=>{
  const result=new Map<string,Slot[]>()
  for(const s of current.value.filter(x=>!x.course_id)){
    const key=JSON.stringify([s.title.trim(),s.teacher.trim()])
    result.set(key,[...(result.get(key)||[]),s])
  }
  return Array.from(result.values())
})
function describe(s:Slot){
  return '周'+s.weekdays.map(d=>'一二三四五六日'[d-1]).join('、')+' '+s.time+' · 第'+s.weeks.join('、')+'周 '+s.location
}
async function load(){
  busy.value=true
  try{
    slots.value=(await api<{items:Slot[]}>('/learning/timetable')).items
    if(!term.value)term.value=slots.value[0]?.term_id||''
    for(const s of slots.value){
      const same=props.courses.filter(c=>c.title===s.title)
      targets.value[s.id]=same.length===1?same[0].id:''
    }
  }catch(e){error.value=(e as Error).message}finally{busy.value=false}
}
onMounted(load)
async function submit(){
  const rows=groups.value.filter(g=>selected.value.includes(g[0].id)).flatMap(g=>{
    const id=g[0].id
    return split.value.includes(id)?g.map(s=>({series_ids:[s.id]})):
      [{series_ids:g.map(s=>s.id),course_id:targets.value[id]||null}]
  })
  busy.value=true
  try{
    const result=await api<{ids:string[]}>('/learning/timetable',{operation_id:crypto.randomUUID(),groups:rows})
    emit('done',result.ids[0])
  }catch(e){error.value=(e as Error).message}finally{busy.value=false}
}
async function unlink(s:Slot){
  if(!confirm('解除这个上课时段与学习课程的关联？已保存的资料和日志会保留。'))return
  busy.value=true
  try{
    await api('/learning/timetable/'+s.id+'?course_id='+s.course_id,undefined,'DELETE')
    await load()
  }catch(e){error.value=(e as Error).message}finally{busy.value=false}
}
</script>
<template>
<section class="learning-card">
  <div class="learning-toolbar"><h2>从课表添加</h2><button class="m3-button" @click="emit('close')">关闭</button></div>
  <p role="alert" v-if="error">{{error}}</p>
  <p v-if="!slots.length && !busy">暂时没有已确认的课表课程。<RouterLink to="/calendar">前往日历导入</RouterLink></p>
  <template v-if="slots.length">
    <label>学期<select v-model="term" @change="selected=[]"><option v-for="[id,name] in terms" :key="id" :value="id">{{name}}</option></select></label>
    <p class="learning-note">勾选想跟进的课程。同一学期同名、同教师的安排默认合并，已有同名课程时可选择接续原日志。</p>
    <article v-for="g in groups" :key="g[0].id" class="study-row">
      <label class="study-check"><input type="checkbox" v-model="selected" :value="g[0].id">{{g[0].title}} {{g[0].teacher}}</label>
      <p class="learning-note" v-for="s in g" :key="s.id">{{describe(s)}}</p>
      <template v-if="selected.includes(g[0].id)">
        <label v-if="g.length>1" class="study-check"><input type="checkbox" v-model="split" :value="g[0].id">按上课时段分开建课</label>
        <label v-if="!split.includes(g[0].id)">加入到<select v-model="targets[g[0].id]"><option value="">新建学习课程</option><option v-for="c in courses" :key="c.id" :value="c.id">{{c.title}} · {{c.goal.slice(0,28)}}</option></select></label>
      </template>
    </article>
    <button v-if="groups.length" class="m3-button m3-button--filled" :disabled="!selected.length||busy" @click="submit">确认添加（{{selected.length}}）</button>
    <details v-if="current.some(x=>x.course_id)"><summary>已关联的上课时段</summary>
      <div class="study-row" v-for="s in current.filter(x=>x.course_id)" :key="s.id">{{s.title}} · {{describe(s)}} → {{courses.find(c=>c.id===s.course_id)?.title}}
        <button class="m3-button" :disabled="busy" @click="unlink(s)">解除关联</button>
      </div>
    </details>
  </template>
</section>
</template>
