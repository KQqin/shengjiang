<script setup>
import { computed } from 'vue'
import {globalFinish,attrs,colors,diff} from './engine.js'
const props=defineProps({s:Object,results:Array})
const emit=defineEmits(['show','next','reveal','exit'])
const phase=computed(()=>props.s.phase)
const last=computed(()=>props.s.round===6)
const labels=computed(()=>last.value?['A 优先自运','B 帮助小微企业']:['A 独立加急','B 参与共建'])
const winners=computed(()=>props.results.filter(p=>p.rank===1))
const hidden=computed(()=>4-(props.s.revealed||0))
const names={low:'未完成的航程',part:'驶向远方',full:'山海同行'}
const asset=name=>'/static/tide/'+name+'.png'
const bg=name=>({backgroundImage:'url('+asset(name)+')'})
const car=p=>({backgroundPosition:(p.id%2)*100+'% '+Math.floor(p.id/2)*100+'%'})
function choose(i,j){
 if(phase.value==='vote')props.s.answers[i]=j
}
</script>
<template>
<div class="voyage">
 <div v-if="phase==='story'" class="tide-art">
  <img :src="asset('global'+s.round)" alt="全局事件剧情">
  <button class="red go" @click="emit('show','countdown',{ms:15000})">开始 15 秒倒计时</button>
 </div>
 <div v-else-if="phase==='countdown'" class="tide-art">
  <img :src="asset('choice'+s.round)" alt="限时抉择">
  <div class="tide-clock" :class="{late:last,urgent:s.ms<=3000}" role="timer"
       :style="{'--remaining':(s.ms/15000*360)+'deg'}">
   <div class="clock-track"></div>
   <div class="clock-face">
    <b :key="Math.ceil(s.ms/1000)">{{Math.ceil(s.ms/1000)}}</b>
    <span>秒</span>
   </div>
  </div>
 </div>
 <div v-else-if="phase==='vote'||phase==='report'" class="panel">
  <div class="banner" :style="bg('choice'+s.round)"></div>
  <div v-if="phase==='vote'" class="headline">请录入四队选择　<span>已录入 {{s.answers.filter(x=>x!==null).length}} / 4</span></div>
  <div v-else class="headline">{{s.summary}}<div>{{s.reward}}</div></div>
  <div v-for="p in s.players" :key="p.id" class="entry">
   <i class="car" :style="car(p)"></i><strong :style="{color:colors[p.id]}">{{p.name}}代表团</strong>
   <template v-if="phase==='vote'">
    <button v-for="(l,j) in labels" :key="j" :class="{active:s.answers[p.id]===j,green:j}" :aria-pressed="s.answers[p.id]===j" @click="choose(p.id,j)">{{s.answers[p.id]===j?'✓ ':''}}{{l}}</button>
   </template>
   <template v-else><b :class="{active:true,green:s.answers[p.id]===1}">{{labels[s.answers[p.id]]}}</b><span>{{diff(p,s.before[p.id])}}</span></template>
  </div>
  <button v-if="phase==='vote'" class="red" :disabled="s.answers.includes(null)" @click="globalFinish(s)">确认并结算</button>
  <button v-else class="red" @click="last?emit('show','ending'):emit('next')">{{last?'揭晓结局':'进入第 3 轮'}}</button>
 </div>
 <div v-else-if="phase==='ending'" class="tide-art" :style="bg(s.ending)">
  <div class="outcome">
   <b>共同结局</b><h1>{{names[s.ending]}}</h1>
   <strong>装船 {{s.boxes}} / 100 箱</strong>
   <div v-if="s.boxes===100">四队合力，最后 20 箱也上了船。<br>小微企业的第一笔海外订单，齐了！</div>
   <div v-else>{{s.helpers?'小微企业的 '+s.helpers*5+' 箱货赶上了这班船。':'汽笛响了，货轮离港。'}}<br>岸上的 {{100-s.boxes}} 箱，还要等下一班。</div>
   <div>{{s.reward}}</div>
   <button class="red" @click="emit('show','finish')">查看建设成果</button>
  </div>
 </div>
 <div v-else-if="phase==='finish'" class="panel">
  <div class="banner" :style="bg('results')"></div>
  <div class="columns">
   <div class="team" v-for="p in s.players" :key="p.id">
    <strong :style="{background:colors[p.id]}">{{p.name}}代表团</strong>
    <i class="car" :style="car(p)"></i>
    <div v-for="k in attrs" :key="k">{{k}}<b>{{p[k]}}</b></div>
   </div>
  </div>
  <button class="red" @click="emit('reveal')">揭晓排名</button>
 </div>
 <div v-else-if="phase==='ranking'" class="panel">
  <div class="banner" :style="bg('rank')"></div>
  <div class="headline">增长分 = 终局综合分 − 开局综合分</div>
  <div class="entry" v-for="(p,i) in results" :key="i">
   <strong>第 {{i<hidden?i+1:p.rank}} 名</strong>
   <span v-if="i<hidden">🔒　待揭晓</span>
   <template v-else><i class="car" :style="car(p)"></i><strong :style="{color:colors[p.id]}">{{p.name}}代表团</strong>
   <span>增长分 {{p.gain>0?'+':''}}{{p.gain}}</span></template>
  </div>
  <button class="red" @click="hidden?emit('reveal'):emit('show','award')">{{hidden?'揭晓第 '+results[hidden-1].rank+' 名':'进入颁奖'}}</button>
 </div>
 <div v-else-if="phase==='award'&&winners.length===1" class="tide-art prize" :style="bg('award')">
   <strong>{{results[0].name}}代表团</strong>
   <div class="medallion"><i class="car" :style="car(results[0])"></i></div>
   <b>增长分 {{results[0].gain>0?'+':''}}{{results[0].gain}}</b>
   <button class="hit" @click="emit('show','review')">回顾航程</button>
 </div>
 <div v-else-if="phase==='award'" class="podium" :style="bg('closing')">
   <h1>{{winners.length>1?'并列冠军':'冠军揭晓'}}</h1>
   <div class="champions"><div v-for="p in winners" :key="p.id">
    <strong>{{p.name}}代表团</strong><i class="car" :style="car(p)"></i>
   </div></div>
   <div class="gain">🏆　增长分 {{results[0].gain>0?'+':''}}{{results[0].gain}}</div>
   <button class="red" @click="emit('show','review')">回顾航程</button>
 </div>
 <div v-else-if="phase==='review'" class="tide-art">
  <img :src="asset('review')" alt="开放融通、开拓创新、包容发展">
  <button class="red epilogue" @click="emit('show','closing')">尾声</button>
 </div>
 <button v-else class="hit closing" :style="bg('closing')" @click="emit('exit')">返回课件</button>
</div>
</template>
