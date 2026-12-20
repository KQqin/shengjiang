<script setup>
import {ref,computed,watch,nextTick,onMounted,onUnmounted} from 'vue'
import {onHide,onShow} from '@dcloudio/uni-app'
import {cueFor,loopCue} from './score.js'
const props=defineProps({phase:String,cover:Boolean,round:Number,ending:String})
const cue=computed(()=>cueFor(props))
const pref='tide.music.v1'
const muted=ref(false),level=ref(30),open=ref(false),blocked=ref(false)
const control=ref(null)
try{
 const settings=JSON.parse(localStorage.getItem(pref))
 if(settings){
  muted.value=settings.muted===true
  if(Number.isInteger(settings.level)&&settings.level>=10&&settings.level<=100)level.value=settings.level
 }
}catch{}
const duck=computed(()=>['ready','walk','auto','rolling','rest','award'].includes(props.phase)?1:.46)
const target=computed(()=>muted.value?0:level.value*duck.value/100)
let player,frame,started=false,visible=true,playingCue
function fade(){
 if(!player)return
 cancelAnimationFrame(frame)
 const switching=playingCue!==cue.value
 const from=player.volume,to=switching?0:target.value,start=performance.now()
 function update(now){
  const t=Math.min(1,(now-start)/(to?550:120))
  player.volume=from+(to-from)*t*t*(3-2*t)
  if(t<1)frame=requestAnimationFrame(update)
  else if(!to){
   player.pause()
   if(switching)play()
  }
 }
 frame=requestAnimationFrame(update)
}
function play(){
 if(!started||!visible||document.hidden||muted.value)return
 if(!player)player=new Audio()
 playingCue=cue.value
 loopCue(player,playingCue)
 blocked.value=false
 player.play().catch(err=>{if(err.name!=='AbortError')blocked.value=true})
 fade()
}
function start(){
 started=true
 open.value=false
 nextTick(play)
}
function toggle(){
 if(!blocked.value)muted.value=!muted.value
 blocked.value=false
 if(!muted.value)start()
 else fade()
}
function adjust(delta){
 level.value=Math.max(10,Math.min(100,level.value+delta))
 muted.value=false
 play()
}
watch([muted,level],()=>{
 try{localStorage.setItem(pref,JSON.stringify({muted:muted.value,level:level.value}))}catch{}
})
watch([target,cue],fade)
watch(()=>props.phase,()=>{open.value=false})
function pause(){
 visible=false
 cancelAnimationFrame(frame)
 if(player){player.pause();player.volume=0}
}
function restore(){visible=true;play()}
function visibility(){document.hidden?pause():restore()}
function outside(e){if(!control.value?.contains(e.target))open.value=false}
onMounted(()=>{
 document.addEventListener('visibilitychange',visibility)
 document.addEventListener('pointerdown',outside)
})
onHide(pause)
onShow(restore)
onUnmounted(()=>{
 started=false
 pause()
 document.removeEventListener('visibilitychange',visibility)
 document.removeEventListener('pointerdown',outside)
 if(player){player.removeAttribute('src');player.load()}
})
defineExpose({start,pause})
</script>
<template>
 <div class="tide-music" ref="control" :class="{cover,board:phase==='ready'}">
  <button class="sound" :aria-label="muted||blocked?'开启音乐':'静音'" :title="muted||blocked?'开启音乐':'静音'" @click="toggle">
   <svg viewBox="0 0 24 24" width="1.25em" height="1.25em" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <path d="M3 9h4l5-4v14l-5-4H3z" fill="currentColor"/>
    <path v-if="muted||blocked" d="m16 9 6 6m0-6-6 6"/>
    <path v-else d="M16 8q4 4 0 8m3-11q7 7 0 14"/>
   </svg>
  </button>
  <button class="volume" aria-label="调节音乐音量" @click="open=!open">{{muted||blocked?'静音':level+'%'}}</button>
  <div v-if="open" class="mixer">
   <button aria-label="减小音量" :disabled="level===10" @click="adjust(-10)">−</button>
   <span>{{level}}%</span>
   <button aria-label="增大音量" :disabled="level===100" @click="adjust(10)">＋</button>
  </div>
 </div>
</template>
<style lang="scss">
.road.tide .tide-music {
 position:absolute;z-index:12;right:1%;top:1%;display:flex;align-items:center;
 font: bold 1.1cqw/1 'Microsoft YaHei',sans-serif;
 background:linear-gradient(#fffdf6,#ffe4ae);border:.1cqw solid #d4a65c;
 border-radius:2em;box-shadow:0 .12em .24em #58230338;
 &.cover {right:13%}
 &.board {right:21.5%;top:2%}
 button {margin:0;padding:0;border:0;background:none;box-shadow:none;height:2.45em;min-width:0}
 .sound {width:2.5em}
 .volume {width:3.35em;border-left:1px solid #d9b879;border-radius:0}
 .mixer {position:absolute;right:0;top:118%;border:1px solid #bd904e;border-radius:2em;background:#fff5db;display:flex;align-items:center;gap:.5em;padding:.25em;box-shadow:0 .2em .5em #44231340}
 .mixer button {height:1.9em;width:1.9em;font-size:1.3em;border-radius:50%;background:#f7dfaf}
}
</style>
