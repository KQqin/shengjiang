<script setup>
import './road.scss'
import {position,tileStyle} from './board.js'
import atlas from 'virtual:road-art'
import Finale from './Finale.vue'
import MemoryGame from './MemoryGame.vue'
import LuckyWheel from './LuckyWheel.vue'
import Dice from './Dice.vue'
import {ref,computed,onUnmounted,watch} from 'vue'
import {revealCount,memoryIcons,teams,cards,pool,attrs,colors,pick,die,draw,nodes,atFork,advance,change,loss,can,cost,diff,fresh,ranks,globalStart,globalFinish} from './engine.js'
const emit=defineEmits(['exit'])
const imageBytes=Uint8Array.from(atob(atlas),c=>c.charCodeAt(0))
const sprite=URL.createObjectURL(new Blob([imageBytes],{type:'image/png'}))
const sheet=new Image(),artReady=ref(false),sheetUrl=ref(sprite)
sheet.onload=()=>{artReady.value=true}
sheet.onerror=()=>{if(sheet.src===sprite)sheet.src=sheetUrl.value='/static/long-road/wheel.png'}
sheet.src=sprite
onUnmounted(()=>URL.revokeObjectURL(sprite))
const root='/static/long-road/',key='party12.longRoad.v1'
const art=name=>'url('+root+name+'.png)'
const pages=['intro','teams','rules1','rules2','rules3']
const storyImage=ref(0)
const page=ref(0),warn=ref(false),saved=ref(false),rules=ref(false)
const state=ref(fresh()),s=computed(()=>state.value),selected=ref(0)
const game=()=>state.value
const me=computed(()=>game().players[game().who]),view=computed(()=>game().players[selected.value])
const phase=computed(()=>game().phase),board=computed(()=>page.value===5)
const results=computed(()=>ranks(game()))
const action=()=>me.value
const teamsNow=()=>game().players
try{saved.value=!!localStorage.getItem(key)}catch{}
function save(){
 if(!board.value)return
 try{localStorage.setItem(key,JSON.stringify(game()));saved.value=true}catch{warn.value=true}
}
watch(()=>JSON.stringify(state.value,(k,v)=>k==="ms"||k==="clocks"?undefined:v),save)
function leave(){if(board.value&&phase.value!=='award'&&!window.confirm('保留本局进度，返回课件？'))return;save();emit('exit')}
function resume(){
 try{let a=JSON.parse(localStorage.getItem(key));if(a?.players?.length!==4)throw Error()
 if(a.phase==='memory'&&a.grid.some(x=>!memoryIcons.includes(x))){
   const names=new Map(a.grid.map((x,i)=>[x,memoryIcons[i]]))
   a.find=a.find.map(x=>names.get(x))
   a.grid=a.grid.map(x=>names.get(x))
   if(!a.chosen.length)a.ms=5000
 }
 state.value=a;selected.value=a.who;page.value=5;if(a.phase==='auction')a.paused=true;if(a.phase==='flip')a.phase='collect';if(a.phase==='rolling'){a.phase='rest';a.ms=1120}}
 catch{warn.value=true;saved.value=false}
}
function start(){
 if(saved.value&&!window.confirm('重新开始会覆盖本机上一局，确定开始？'))return
 state.value=fresh();page.value=5;begin()
}
function guide(){rules.value=true;page.value=2}
function goBack(){if(rules.value){rules.value=false;page.value=5}else page.value--}
function show(phase,fields={}){Object.assign(game(),fields,{phase})}
function begin(){
 let g=game();selected.value=g.who
 change(action(),{资金:10})
 show('ready',{used:false,shield:false,remaining:0,card:null,notice:'行动开始 · 资金 +10'})
}
function nextRound(){
 let g=game();g.round++;g.who=0;selected.value=0;g.shield=false
 teamsNow().forEach(p=>{p.protected=false;p.broke=false})
 if(g.round===5)show('draw',{bonus:true})
 else begin()
}
function end(){
 let g=game()
 if(g.who<3){g.who++;begin()}
 else if([3,7,9].includes(g.round))globalStart(g)
 else if(g.round===10)show('finish')
 else nextRound()
}
function message(title,body,after='end'){
 show('message',{title,body,after})
}
function apply(title,delta,reason=''){
 const p=action(),b={...p};change(p,delta)
 message(title,[reason,diff(p,b)].filter(Boolean).join(' · '))
}
function roll(mode='move',n=1){
 show('rolling',{mode,values:Array.from({length:n},die),ms:1750})
}
function move(steps){
 let p=action(),g=game()
 if(p.fog){
   let actual=Math.ceil(steps/2)
   let hit=p.hits.findLast(x=>x.pending)
   if(hit){hit.pending=false;hit.result=steps+' → '+actual+' 步，第 '+g.round+' 轮解除'}
   g.notice='迷雾 · '+steps+' 步减至 '+actual+' 步';steps=actual;p.fog=''
 }else g.notice='前进 '+steps+' 步'
 show('walk',{remaining:steps,ms:120})
}
function step(){
 let g=game(),p=action()
 if(!g.remaining)return land()
 if(atFork(p)&&!g.picked)return show('fork')
 g.picked=false;advance(p);g.remaining--;g.ms=415
}
function route(bridge){
 if(bridge)action().dir=action().pos===17?1:-1
 show('walk',{picked:true,ms:0})
}
function land(){
 let g=game(),p=action(),n=nodes[p.pos-1]
 g.spot=n.name
 if(n.type==='普通'){
  let e=n.effects[Math.random()<.7?0:1],b={...p};change(p,e.delta)
  return show('auto',{notice:e.label+' · '+diff(p,b),ms:1400})
 }
 if(n.type==='补给'){
  if(p.id===2)change(p,{物资:10})
  return show(g.round===10?'supply':'draw',{bonus:false})
 }
 if(n.type==='惩罚'){
   if(g.shield)return message('应急保障','出发前使用的保障卡已生效，本次免损')
   const id=pickId(n);return show('hazard',{event:cards.find(x=>x.id===id)})
 }
 if(n.type==='事件'){
  if(!g.games.length)g.games=[0,1,2,3]
  const id=g.games.splice(Math.floor(Math.random()*g.games.length),1)[0]
  const bg=pick(n.backgroundIds||[])
  show('mini',{mini:id,story:cards.find(x=>x.id===bg)?.story})
 }else if(n.cards.length){
  let id=pickId(n);show('decision',{event:cards.find(x=>x.id===id)})
 }else{
  let m=g.market++%3
  show(['invest','auction','trade'][m],{stake:10,leader:-1,prices:[0,0,0,0],price:0,paused:false,ms:m===1?15000:30000,target:-1})
 }
}
function pickId(n){return pick(n.cards)}
function reveal(i){show('flip',{newCard:draw(),choice:i,ms:2810})}
function collect(i){
 let g=game()
 if(i>=0)action().hand.splice(i,1,g.newCard)
 if(!g.bonus)return end()
 if(g.who===3){g.who=0;g.bonus=false;begin()}
 else{selected.value=++g.who;show('draw')}
}
function inspect(i){
 let g=game();if(g.used||g.phase!=='ready'||selected.value!==g.who)return
 show('item',{slot:i,card:action().hand[i]})
}
function valid(t){
 let p=action(),g=game(),id=g.card?.id
 if(t===p)return false
 if(!['T13','T15'].includes(id))return true
 if(t.protected||g.round===10&&t.id<g.who)return false
 return id==='T13'?!t.fog:t.资金>=6&&p.资金<=195
}
function use(t){
 let g=game(),p=action(),c=g.card
 if(g.used||!c||t&&!valid(t))return
 p.hand.splice(g.slot,1);g.used=true;g.notice=c.name+' · 已使用'
 let hit
 if(t){
   hit={round:g.round,from:p.name,to:t.name,card:c.name,negative:c.kind==='干扰',result:''}
   if(hit.negative)t.protected=true
   t.hits.push(hit)
 }
 switch(c.id){
 case 'T02':return roll('move',2)
 case 'T07':g.shield=true;break
 case 'T04':change(p,{资金:20});break
 case 'T01':return show('navigate')
 case 'T13':t.fog=p.name;hit.pending=true;hit.result='下次移动减半';break
 case 'T10':case 'T15':{
  let a=p.资金,b=t.资金,amount=c.id==='T10'?15:Math.min(4+die(),t.资金-1,200-p.资金)
  change(p,{资金:amount});change(t,{资金:c.id==='T10'?15:-amount})
  hit.result=p.name+' +'+(p.资金-a)+'，'+t.name+' '+(t.资金>=b?'+':'')+(t.资金-b)
  g.notice=hit.result;break
 }
 case 'T11':return duel(t,true)
 }
 show('ready')
}
function duel(t,via=false){
 show('duel',{target:t.id,via,throws:[null,null],clocks:[0,0],tie:false})
}
function toss(i){
 let g=game();if(g.throws[i])return
 g.throws[i]=[die(),die()];g.clocks[i]=1750
}
const sum=a=>a.reduce((x,y)=>x+y,0)
function judge(){
 let g=game(),p=action(),t=teamsNow()[g.target],a=sum(g.throws[0]),b=sum(g.throws[1])
 if(a===b){g.tie=true;return}
 let w=a>b?p:t,l=a>b?t:p,x=w.资金,y=l.资金
 change(w,{资金:20});change(l,{资金:5})
 let text=w.name+' +'+(w.资金-x)+'  ·  '+l.name+' +'+(l.资金-y)
 if(g.via)t.hits.at(-1).result=text
 message(a+' 比 '+b+' · '+w.name+'胜出','资金　'+text,g.via?'ready':'end')
}
function play(){
 let g=game()
 if(!g.mini)return show('opponent')
 if(g.mini===1)return show('timing',{ms:0})
 if(g.mini===2){
   let a=[...memoryIcons],grid=[]
   while(a.length)grid.push(a.splice(Math.floor(Math.random()*a.length),1)[0])
   let indices=[0,1,2,3,4,5,6,7,8]
   return show('memory',{grid,find:[1,2,3].map(()=>grid[indices.splice(Math.floor(Math.random()*indices.length),1)[0]]),chosen:[],ms:5000})
 }
 show('wheel',{again:false,win:-1,ms:0})
}
function clockPos(){return Math.abs((game().ms/12)%200-100)}
function stop(){
 let n=Math.abs(clockPos()-50)
 apply('精准停表',{资金:n<=5?25:n<=15?15:n<=30?10:2},'偏差 '+n.toFixed(1)+'%')
}
function guess(i){
 let g=game();if(g.ms>0||g.chosen.includes(i))return
 g.chosen.push(i)
 if(g.chosen.length===3){
   let n=g.chosen.filter(k=>g.find.includes(g.grid[k])).length
   apply('命中 '+n+' 个',{物资:[0,5,10,20][n]})
 }
}
function wheel(){
 let g=game(),i=g.win
 if(i===7&&!g.again)return show('wheel',{again:true,win:-1,ms:0})
 if(i===6&&g.round<10)return show('draw',{bonus:false})
 apply('幸运转盘',[{资金:20},{物资:15},{科技:10},{开放度:10},{民心:10},{资金:-5}][i]||{资金:10})
}
function canBid(t,n){
 const g=game()
 return g.phase==='auction'&&!g.paused&&g.ms>0&&g.leader!==t.id&&g.price+n<=t.资金
}
function quote(t,n){
 if(!canBid(t,n))return
 const g=game()
 g.leader=t.id;g.price+=n;g.prices[t.id]=g.price
}
function auction(){
 let g=game(),t=teamsNow()[g.leader]
 if(!t)return message('本次流拍','没有队伍出价')
 let b={...t};change(t,{资金:-g.price,物资:30});message(t.name+'竞拍成功','成交价 '+g.price+'　'+diff(t,b))
}
function trade(){
 let g=game(),p=action(),t=teamsNow()[g.target],a={...p},b={...t}
 change(p,{资金:p.id===0?-15:-20,物资:15});change(t,{资金:t.id===0?25:20,物资:-15})
 message('交换成功',p.name+' '+diff(p,a)+' ｜ '+t.name+' '+diff(t,b))
}
function aid(t){change(t,{物资:-5,民心:5});message(t.name+'支援成功',t.name+' 物资 −5，民心 +5 · '+action().name+' 免损')}
const factors=[1,1,.5,.5,.25,0]
function risk(n){
 let d=loss(action(),game().event.choices[0],factors[n-1])
 return Object.entries(d).map(([k,v])=>k+' '+v).join('　')
}
function tick(ms){
 if(!board.value)return
 let g=game(),q=g.phase
 if(['memory','wheel'].includes(q)&&!artReady.value)return
 if(q==='timing'){g.ms+=ms;return}
 if(q==='duel'){
  if(!g.tie){
    if(g.clocks.some(Boolean))g.clocks=g.clocks.map(x=>Math.max(0,x-ms))
    if(g.throws.every(Boolean)&&!g.clocks.some(Boolean))judge()
  }
  return
 }
 if(!['rolling','rest','walk','auto','flip','auction','trade','memory','wheel'].includes(q)||q==='auction'&&g.paused||q==='wheel'&&g.win<0||q==='memory'&&g.ms<=0)return
 g.ms=Math.max(0,g.ms-ms);if(g.ms)return
 if(q==='rolling')show('rest',{ms:1120})
 else if(q==='rest'){
   let v=g.values[0]
   if(g.mode==='move')move(sum(g.values))
   else if(g.mode==='rescue')show('rescueResult')
   else apply('掷出 '+v+' 点',{资金:g.stake*(v<=2?-1:v<=4?0:1)})
 }else if(q==='walk')step()
 else if(q==='auto')end()
 else if(q==='flip')show('collect')
 else if(q==='auction')auction()
 else if(q==='trade')message('交换超时','双方资源不变')
 else if(q==='wheel')wheel()
}
for(const file of ['bay','board','cars','icons','back','r','sr','teams','rules1','rules2','rules3','g3','g7','g9','finish','ranking','award']){const image=new Image();image.src=root+file+'.png'}
let last=performance.now()
const timer=setInterval(()=>{let now=performance.now();tick(now-last);last=now},32)
onUnmounted(()=>clearInterval(timer))

function pieceStyle(p){
 const group=teamsNow().filter(t=>t.pos===p.pos)
 const scale=(p.pos>32 ? .7 : p.pos>=23&&p.pos<=28 ? .88 : 1)*(group.length>1 ? .68:1)
 return {...position(p.pos,group.length,group.indexOf(p)),...car(p.id),'--scale':scale}
}

function car(i){return {backgroundPosition:(i%2)*100+'% '+Math.floor(i/2)*100+'%'}}
function face(c){return {backgroundImage:art(c.rarity.toLowerCase()),backgroundPosition:(pool.items.findIndex(a=>a.id===c.id)%4)*100/3+'% center'}}
const head={draw:'请选择一张道具卡',flip:'道具揭晓',collect:'获得道具',fork:'桥头选路',target:'选择目标',item:'使用道具',navigate:'精准导航',history:'道具影响记录',supply:'末轮补给',duel:'骰子对决',opponent:'选择对手',mini:'事件挑战',timing:'精准停表',memory:'记忆挑战',wheel:'幸运转盘',invest:'风险投资',auction:'限时竞拍',trade:'物资交换',aid:'小队求援',rescue:'掷骰自救'}
const title=computed(()=>{let g=game(),q=g.phase
 if(['rolling','rest','rescueResult'].includes(q))return g.mode==='rescue'?'掷骰自救':g.mode==='move'?'掷骰前进':'投资结果'
 return head[q]||(q==='message'?g.title:g.event?.title)})
const rescue=computed(()=>phase.value==='rescue'||phase.value==='rescueResult'||['rolling','rest'].includes(phase.value)&&game().mode==='rescue')
const seats=computed(()=>teamsNow().filter(t=>t!==action()))
function csv(){
 const rows=teamsNow().flatMap(p=>p.hits.map(h=>[h.round,h.from,h.to,h.card,h.negative?'是':'否',h.result]))
 const url=URL.createObjectURL(new Blob(['\ufeff轮次,来源,目标,道具,负面,结果\n'+rows.map(a=>a.join(',')).join('\n')],{type:'text/csv'}))
 const a=document.createElement('a');a.href=url;a.download='山河共建-道具记录.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),500)
}
function shuffleRank(){
 const g=game()
 if(g.phase==='finish'&&g.revealed)return show('ranking')
 const count=g.phase==='finish'?0:g.revealed
 show('ranking',{revealed:revealCount(results.value,count)})
}
</script>

<template>
<div class="road" :style="{'--road-sheet':'url('+sheetUrl+')'}">
 <div class="stage">
  <template v-if="!board">
   <div class="sheet" :class="'sheet'+page" :style="{backgroundImage:art(pages[page])}">
    <button v-if="!page" class="original" @click="page++">认识四支代表团</button>
    <button v-else class="original" :class="{returning:page===4&&rules}" @click="page<4?page++:rules?goBack():start()">{{page===1?'查看游戏规则':page===4?(rules?'返回本局':'开始游戏'):'下一页'}}</button>
    <button v-if="page>=3" class="previous" @click="page--">上一页</button>
    <button v-if="page<3||rules" class="corner" @click="!page?leave():goBack()">{{!page?'返回课件':rules?'返回本局':'上一步'}}</button>
    <button v-if="saved&&!page" class="resume" @click="resume">继续本局</button>
   </div>
  </template>
  <Finale v-else-if="['finish','ranking','award'].includes(phase)" :phase="phase" :players="s.players"
    :results="results" :revealed="s.revealed||0" @reveal="shuffleRank" @page="show($event)" @exit="leave" />
  <div v-else-if="phase==='story'" class="sheet story" :class="['story'+s.round,{illustrated:storyImage===s.round}]">
   <div v-if="storyImage!==s.round" class="story-copy">
    <small>第 {{s.round}} 轮 · 全局事件</small>
    <h1>{{s.event.title}}</h1><p>{{s.event.story}}</p>
   </div>
   <img :src="root+'g'+s.round+'.png'" :alt="s.event.title" @load="storyImage=s.round" @error="storyImage=0">
   <button class="original" @click="show('vote')">进入抉择</button>
  </div>
  <template v-else>
   <div class="top"><strong>漫漫长路 <em>山河共建</em></strong><div>第 {{s.round}} 轮　/　共 10 轮</div><div><button @click="guide">游戏规则</button><button @click="leave">返回课件</button></div></div>
   <div class="playfield">
    <div class="map">
     <div v-for="n in nodes" :key="n.id" class="tile" :class="{bridge:n.id>32,current:me.pos===n.id}"
       :style="tileStyle(n)" :title="n.name+' · '+n.type"><i></i></div>
     <div v-for="p in s.players" :key="p.id" class="car piece" :class="{active:p===me}" :style="pieceStyle(p)"></div>
     <div v-if="phase==='auto'||phase==='walk'" class="bubble">{{phase==='walk'?s.notice+' · 剩余 '+s.remaining+' 步':s.notice}}</div>
    </div>
    <div class="side">
     <div class="tabs"><button v-for="p in s.players" :key="p.id" :style="{color:selected===p.id?'white':colors[p.id],background:selected===p.id?colors[p.id]:''}" @click="selected=p.id">{{p.name}}</button></div>
     <div class="identity"><i class="car" :style="car(selected)"></i><div>{{view.name}}代表团<small>{{selected===s.who?'当前行动':'查看中'}} · {{nodes[view.pos-1].name}}</small></div></div>
     <button :disabled="phase!=='ready'" class="history" @click="show('history')">{{view.fog?view.fog+'施加迷雾 · 下次减半':'受道具影响 '+view.hits.length+' 次'}} {{view.protected?'· 已保护':''}} ›</button>
     <div class="stats"><div v-for="(k,i) in attrs" :key="k"><i :style="{backgroundPosition:i%3*50+'% '+Math.floor(i/3)*100+'%'}"></i><span>{{k}}<b>{{view[k]}}</b></span></div></div>
     <div class="label">我的道具　{{view.hand.length}} / 2</div>
     <div class="hand"><button v-for="(c,i) in view.hand" :key="i" :style="face(c)" :aria-label="c.name" @click="inspect(i)"></button><span v-if="!view.hand.length">暂无道具</span></div>
     <small>{{selected!==s.who?'当前由'+me.name+'行动':s.notice}}</small>
     <button v-if="selected!==s.who" @click="selected=s.who">回到{{me.name}}</button>
     <button v-else class="red" :disabled="phase!=='ready'" @click="roll()">{{phase==='ready'?'直接掷骰':'行动中'}}</button>
    </div>
   </div>
   <div v-if="!['ready','walk','auto'].includes(phase)" class="veil">
    <div v-if="['wheel','memory'].includes(phase)&&!artReady" class="dialog">正在载入游戏图案…</div>
    <LuckyWheel v-else-if="phase==='wheel'" :win="s.win" :again="s.again" :round="s.round" :team="me.name" :ms="s.ms"
      @spin="show('wheel',{win:Math.floor(Math.random()*pool.wheel.length),ms:3600})" />
    <MemoryGame v-else-if="phase==='memory'" :grid="s.grid" :find="s.find" :chosen="s.chosen" :ms="s.ms" @guess="guess" />
    <div v-else class="dialog" :class="{wide:['vote','report','auction','trade','aid','duel'].includes(phase)||rescue}">
     <small>第 {{s.round}} 轮　·　{{['vote','report'].includes(phase)?'全局事件':phase==='history'?view.name:me.name+'代表团'}}</small>
     <h1>{{title}}</h1>
     <template v-if="phase==='message'"><p>{{s.body}}</p><button class="red" @click="s.after==='ready'?show('ready'):end()">{{s.after==='ready'?'继续行动':'返回棋盘'}}</button></template>
     <template v-if="phase==='fork'"><p>还剩 {{s.remaining}} 步，请选择路线</p><button @click="route(false)">继续向前</button><button class="red" @click="route(true)">驶上大桥</button></template>
     <template v-if="phase==='history'">
      <p>{{view.name}} · 负面影响 {{view.hits.filter(h=>h.negative).length}} 次　{{view.protected?'本轮已获干扰保护':''}}</p>
      <div class="hits"><p v-for="(h,i) in view.hits" :key="i">第 {{h.round}} 轮　{{h.from}} · {{h.card}}　{{h.result}}</p></div>
      <button @click="csv">导出全局记录</button><button class="red" @click="show('ready')">返回棋盘</button>
     </template>
     <template v-if="phase==='item'">
      <div class="card" :style="face(s.card)"></div><p>{{s.card.effect}}</p>
      <button @click="show('ready')">取消</button><button class="red" @click="['互动','干扰'].includes(s.card.kind)?show('target'):use()">使用{{s.card.name}}</button>
     </template>
     <template v-if="phase==='target'||phase==='opponent'">
      <div class="row"><button v-for="t in seats" :key="t.id" :disabled="phase==='target'&&!valid(t)" @click="phase==='target'?use(t):duel(t)"><i class="car" :style="car(t.id)"></i>{{t.name}}</button></div>
      <button @click="show(phase==='target'?'item':'mini')">返回</button>
     </template>
     <template v-if="phase==='navigate'"><button v-for="i in 6" :key="i" @click="move(i)">{{i}}</button></template>
     <template v-if="phase==='supply'"><button @click="apply('补给',{资金:15})">资金 +15</button><button @click="apply('补给',{物资:15})">物资 +15</button></template>
     <template v-if="phase==='draw'">
      <p>{{s.bonus?'第 5 轮免费抽取 · 本轮可用':'补给道具 · 下次行动可用'}}</p>
      <button v-for="i in 3" :key="i" class="backcard" :aria-label="'抽取第'+i+'张'" @click="reveal(i)"></button>
     </template>
     <div v-if="['flip','collect'].includes(phase)" class="flipbox" :class="{spinning:phase==='flip'}"><div class="backcard"></div><div v-if="phase==='collect'||s.ms<=540" class="card" :style="face(s.newCard)"></div></div>
     <template v-if="phase==='collect'">
      <p>{{s.newCard.effect}}</p><button v-if="me.hand.length<2" class="red" @click="collect(me.hand.length)">收入背包</button>
      <template v-else><button v-for="(c,i) in me.hand" :key="i" @click="collect(i)">替换{{c.name}}</button><button @click="collect(-1)">放弃新卡</button></template>
     </template>
     <template v-if="phase==='decision'">
      <p>{{s.event.story}}</p><button v-for="x in s.event.choices" :key="x.key" class="line" :disabled="!can(me,x)" @click="apply(s.event.title,cost(me,x),x.feedback)">{{x.key}}　{{x.label}}</button>
      <button v-if="!s.event.choices.some(x=>can(me,x))" @click="end">资源不足，返回棋盘</button>
     </template>
     <template v-if="phase==='hazard'"><p>{{s.event.story}}</p><p>预计损失　{{risk(1)}}</p><button class="red" @click="show('aid')">向其他小队求援</button><button @click="show('rescue')">直接掷骰自救</button></template>
     <template v-if="phase==='aid'"><p>支援方物资 −5、民心 +5　｜　{{me.name}}免损</p><div class="row"><button v-for="t in s.players" :key="t.id" :disabled="t===me||t.物资<5" @click="aid(t)"><i class="car" :style="car(t.id)"></i>{{t.name}}{{t===me?'求援':'支援'}}</button></div><button @click="show('rescue')">无人支援，掷骰自救</button></template>
     <div v-if="rescue||phase==='rolling'||phase==='rest'" class="row">
      <div>
       <div v-if="phase!=='rescue'" class="row"><Dice v-for="(n,i) in s.values" :key="i" :value="n" :rolling="phase==='rolling'"/></div>
       <button v-if="phase==='rescue'" class="red" @click="roll('rescue')">开始掷骰</button>
       <button v-else-if="phase==='rescueResult'" class="red" @click="apply('自救结算',loss(me,s.event.choices[0],factors[s.values[0]-1]))">确认结算</button>
       <h2 v-else>{{phase==='rolling'?'正在掷骰…':sum(s.values)+' 点'}}</h2>
      </div>
      <div v-if="rescue" class="box"><b>{{s.event.title}} · 自救规则</b><p v-for="(n,i) in [1,3,5,6]" :key="i" :class="{lit:phase!=='rolling'&&phase!=='rescue'&&factors[n-1]===factors[s.values[0]-1]}">{{['1–2 点 全损','3–4 点 减半','5 点 损失四分之一','6 点 免损'][i]}}　{{risk(n)}}</p><small>已计入减免，损失向上取整</small></div>
     </div>

     <template v-if="phase==='mini'"><p>{{s.story}}</p><h2>{{pool.games[s.mini][0]}}</h2><p>{{pool.games[s.mini][1]}}</p><button class="red" @click="play">开始挑战</button></template>
     <template v-if="phase==='duel'">
      <p>双方各掷两枚骰子，总和较大者胜</p>
      <div class="row"><div v-for="(t,i) in [me,s.players[s.target]]" :key="i" class="box">
       <i class="car" :style="car(t.id)"></i>
       <div class="row"><Dice v-for="(n,j) in s.throws[i]||[1,1]" :key="j" :value="n" :rolling="s.clocks[i]>0"/></div>
       <button :style="{background:colors[t.id],color:'white'}" :disabled="!!s.throws[i]" @click="toss(i)">{{t.name}}{{!s.throws[i]?'掷骰':s.clocks[i]?'掷骰中':' '+sum(s.throws[i])+' 点'}}</button>
      </div></div><button v-if="s.tie" class="red" @click="duel(s.players[s.target],s.via)">平局，双方重掷</button>
     </template>
     <template v-if="phase==='timing'"><p>指针越靠近中央，奖励越高</p><div class="track"><i :style="{left:clockPos()+'%'}"></i></div><button class="red" @click="stop">停！</button></template>
     <template v-if="phase==='invest'"><p>智能农场 · 1–2 点失去本金，3–4 点返还本金，5–6 点双倍返还</p><div><button v-for="n in [10,20,30]" :key="n" :disabled="me.资金<n||me.broke" :class="{lit:n===s.stake}" @click="s.stake=n">{{n}} 资金</button></div><button @click="end">放弃</button><button class="red" :disabled="me.资金<s.stake||me.broke" @click="roll('invest')">确认投资</button></template>
     <template v-if="phase==='auction'||phase==='trade'">
      <h2>{{phase==='auction'?'补给箱 · 物资 +30':'请'+me.name+'选择交易小队'}}　{{Math.ceil(s.ms/1000)}} 秒 <button v-if="phase==='auction'" @click="s.paused=!s.paused">{{s.paused?'继续':'暂停'}}</button></h2>
      <p v-if="phase==='auction'">当前最高价 {{s.price}}　{{s.leader<0?'等待出价':s.players[s.leader].name+'领先'}}</p>
      <div class="row"><div class="box" v-for="t in s.players" :key="t.id" :class="{lit:(phase==='auction'?s.leader:s.target)===t.id}">
       <b :style="{color:colors[t.id]}">{{t.name}}</b><i class="car" :style="car(t.id)"></i>
       <template v-if="phase==='auction'"><small>资金 {{t.资金}}</small><p>{{s.prices[t.id]?'报价 '+s.prices[t.id]:'未出价'}}</p><button v-for="n in [5,10]" :key="n" :disabled="!canBid(t,n)" @click="quote(t,n)">+{{n}}</button></template>
       <button v-else :disabled="me===t||t.物资<15||t.资金>(t.id===0?175:180)||me.资金<20||me.物资>185" @click="s.target=t.id">{{me===t?'发起方':s.target===t.id?'已选中':'选择'+t.name}}</button>
      </div></div>
      <template v-if="phase==='trade'"><p>{{me.name}}支付 20 资金　⇄　{{s.players[s.target]?.name||'对方'}}交付 15 物资</p><button @click="end">拒绝交易</button><button class="red" :disabled="s.target<0" @click="trade">同意交换</button></template>
      <p v-else>主持人按当前最高价加价，出价不能超过本队资金</p>
     </template>
     <template v-if="phase==='vote'||phase==='report'">
      <p>{{phase==='vote'?s.event.story:s.summary}}</p>
      <div v-if="phase==='vote'" class="row"><b v-for="x in s.event.choices" :key="x.key">{{x.key}}　{{x.label}}</b></div>
      <div class="row"><div class="box" v-for="t in s.players" :key="t.id">
       <b :style="{color:colors[t.id]}">{{t.name}}</b><i class="car" :style="car(t.id)"></i>
       <div v-if="phase==='vote'"><button v-for="(x,j) in s.event.choices" :key="j" :disabled="!can(t,x)" :class="{lit:s.answers[t.id]===j}" @click="s.answers[t.id]=j">{{x.key}}</button></div>
       <template v-else><b>{{s.event.choices[s.answers[t.id]].label}}</b><p>{{diff(t,s.before[t.id])}}</p></template>
      </div></div>
      <div v-if="phase==='vote'">四队同时选，已录入 {{s.answers.filter(x=>x!==null).length}} / 4　<button class="red" :disabled="s.answers.includes(null)" @click="globalFinish(s)">确认结算</button></div>
      <div v-else><small>{{s.event.special}}</small><button class="red" @click="nextRound">进入第 {{s.round+1}} 轮</button></div>
     </template>

    </div>
   </div>
  </template>
  <small v-if="warn" class="warning">存档不可用，请勿刷新</small>
 </div>
</div>
</template>
