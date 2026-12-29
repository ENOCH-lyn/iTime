import {api} from './api'
export interface Log {
  id:string; course_id:string; studied_at:string; run_id:string|null; version:number
  progress:string; kind:string; mastery:string; notes:string; seconds:number|null
  difficulty:string; next_step:string; material:string; resolved?:boolean
}
export const getLogs=()=>api<{items:Log[]}>('/learning/logs')
export function download(name:string,body:string,type='text/plain'){
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([body],{type})); a.download=name; a.click()
  window.setTimeout(()=>URL.revokeObjectURL(a.href),1500)
}
export const dateText=(d:string)=>new Date(d).toLocaleString('zh-CN',{year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false})
export function stats(items:Log[]){
  return {classroom:items.find(x=>x.kind==='上课')?.progress,personal:items.find(x=>x.kind!=='上课')?.progress,
    mastered:items.find(x=>x.mastery==='已掌握')?.progress,
    minutes:Math.round(items.reduce((n,x)=>n+(x.seconds||0),0)/60),
    issues:items.filter(x=>x.difficulty&&!x.resolved).length}
}
