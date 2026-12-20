import events from './events.json' with {type:'json'}
import cfg from './data.json' with {type:'json'}
export const {teams,cards,interaction:pool}=cfg
export const memoryIcons=['船锚','麦穗','小巴','苹果','木箱','钥匙','帆船','灯泡','星星']
export const attrs=Object.keys(teams[0].initial)
export const colors=['#1674bc','#468824','#df680d','#8450ad']
export const pick=a=>a[Math.floor(Math.random()*a.length)]
export const die=()=>pick([1,2,3,4,5,6])
export const cap=k=>['资金','物资'].includes(k)?200:100
export const score=p=>attrs.reduce((n,k)=>n+p[k]*Math.round(100*cfg.scoring.weights[k]),0)/100
export const diff=(p,b)=>attrs.filter(k=>p[k]!==b[k]).map(k=>k+' '+(p[k]>b[k]?'+':'')+(p[k]-b[k])).join('　')||'属性不变'
export const draw=(r=Math.random()<.7?'R':'SR')=>pick(pool.items.filter(x=>x.rarity===r))
export const nodes=[...cfg.nodes,...['普通','事件','抉择','事件','普通'].map((type,i)=>({id:33+i,name:'跨海大桥',type,effects:cfg.nodes[i?3:19].effects,cards:cards.filter(x=>x.type==='抉择').map(x=>x.id)}))]
export const atFork=p=>[1,17].includes(p.pos)&&!p.lock
export function advance(p){
 if(p.dir){
   p.pos=p.pos===17?33:p.pos===1?37:p.pos+p.dir
   if(p.pos===38||p.pos===32){p.pos=p.dir===1?1:17;p.dir=0;p.lock=true}
 }else{p.pos=p.pos%32+1;p.lock=false}
}
export function change(p,delta){
 for(const [k,n] of Object.entries(delta)) p[k]=Math.max(0,Math.min(cap(k),p[k]+n))
 for(const k of ['资金','物资'])if(!p[k]){
   p[k]=15;p.民心=Math.max(0,p.民心-(k==='资金'?5:10))
   if(k==='资金')p.broke=true
 }
}
export function loss(p,x,f=1){
 return Object.fromEntries(Object.entries(x.delta).map(([k,v])=>[k,-Math.ceil(Math.max(0,-v-(p.id===1&&x.tag==='灾害'&&cap(k)===200?5:0))*f)]))
}
export function cost(p,x){
 const d={...x.delta}
 if(p.id===3&&x.tag==='研发'&&d.资金<0)d.资金=Math.min(d.资金+5,0)
 if(p.id===0&&x.tag==='贸易'){d.资金=(d.资金||0)+10;d.开放度=(d.开放度||0)+2}
 return d
}
export const can=(p,x)=>Object.entries(cost(p,x)).every(([k,n])=>cap(k)!==200||p[k]+n>=0)
export function fresh(){
 return {round:1,who:0,phase:'ready',players:teams.map((t,id)=>({...t.initial,id,name:t.team,pos:t.start,dir:0,lock:false,hand:[draw('R')],hits:[]})),deck:shuffleDeck(),market:0,log:[],used:false,remaining:0}
}
export function ranks(s){
 let rows=s.players.map(p=>({...p,end:score(p),gain:Number((score(p)-teams[p.id].base).toFixed(2))}))
 rows.sort((a,b)=>b.gain-a.gain)
 rows.forEach((p,i)=>{let q=rows[i-1];p.rank=q&&q.gain===p.gain?q.rank:i+1})
 return rows
}
// 每次从榜尾向前揭晓一个名次，同名次一起展开。
export function revealCount(rows,count){
 if(count>=rows.length)return rows.length
 const rank=rows[rows.length-count-1].rank
 return rows.filter(t=>t.rank>=rank).length
}
function shuffled(list){
 const bag=[...list], result=[]
 while(bag.length)result.push(bag.splice(Math.floor(Math.random()*bag.length),1)[0])
 return result
}
// 四张一组，保证每种小游戏各出现一次。整副牌只在开局洗一次。
export function shuffleDeck(){
 const piles=[0,1,2,3].map(id=>shuffled(events.filter(e=>e.mini===id)))
 return Array.from({length:6},()=>shuffled(piles.map(p=>p.pop()))).flat()
}
export function globalStart(s){
 s.before=s.players.map(p=>({...p}))
 s.answers=[null,null,null,null]
 s.phase='story'
}
export function globalFinish(s){
 if(s.phase!=='vote'||s.answers.length!==4||!s.answers.every(v=>v===0||v===1))return
 const n=s.answers.filter(Boolean).length
 s.helpers=n
 if(s.round===6){
   s.boxes=80+5*n
   s.ending=n===4?'full':n>=2?'part':'low'
   s.summary=n+' 队帮忙，共装船 '+s.boxes+' 箱'
   s.reward=n===4?'全体开放度 +10、资金 +10':n>=2?'全体开放度 +5':'本次无额外集体奖励'
 }else{
   s.summary=n+' 队参与共建，'+(n>=3?'智慧港口建成！':'平台暂未启动')
   s.reward=n>=3?'申报资料可以重复使用，货车不用来回跑了。':'至少需要三队参与，才能建成共享平台。'
 }
 s.players.forEach((p,i)=>{
   const help=s.answers[i]===1
   if(s.round===2){
     change(p,!help?{资金:15}:n>=3?{资金:15,科技:5,开放度:5}:{资金:5})
   }else{
     change(p,{资金:(help?0:20)+(n===4?10:0),开放度:n===4?10:n>=2?5:0,民心:help?2:0})
   }
 })
 s.phase='report'
}
