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
 if(p.id===0&&x.tag==='贸易')d.资金=(d.资金||0)+5
 return d
}
export const can=(p,x)=>Object.entries(cost(p,x)).every(([k,n])=>cap(k)!==200||p[k]+n>=0)
export function fresh(){
 return {round:1,who:0,phase:'ready',players:teams.map((t,id)=>({...t.initial,id,name:t.team,pos:t.start,dir:0,lock:false,hand:[draw('R')],hits:[]})),games:[],market:0,log:[],used:false,remaining:0}
}
export function ranks(s){
 let rows=s.players.map(p=>({...p,end:score(p),gain:Number((score(p)-teams[p.id].base).toFixed(2))}))
 rows.sort((a,b)=>b.gain-a.gain||b.民心-a.民心||b.廉洁-a.廉洁)
 rows.forEach((p,i)=>{let q=rows[i-1];p.rank=q&&q.gain===p.gain&&q.民心===p.民心&&q.廉洁===p.廉洁?q.rank:i+1})
 return rows
}
// 每次从榜尾向前揭晓一个名次，同名次一起展开。
export function revealCount(rows,count){
 if(count>=rows.length)return rows.length
 const rank=rows[rows.length-count-1].rank
 return rows.filter(t=>t.rank>=rank).length
}
export function globalStart(s){
 s.before=s.players.map(p=>({...p}))
 s.event=cards.find(x=>x.round===s.round&&x.type==='全局')
 s.answers=[null,null,null,null]
 for(let p of s.players){
  if(s.round===3)change(p,{资金:p.廉洁>=60?10:p.廉洁<40?-10:0})
  if(s.round===9)change(p,loss(p,{delta:{资金:-10,物资:-15},tag:'灾害'}))
 }
 s.phase='story'
}
export function globalFinish(s){
 if(s.phase!=='vote'||s.answers.includes(null))return
 const n=s.answers.filter(i=>i<2).length
 s.summary=s.round===3?'四队完成核查':n+' 队参与'+(s.round===7?'共建':'救援')
 s.players.forEach((p,i)=>{
   let a=s.answers[i]
   change(p,cost(p,s.event.choices[a]))
   if(s.round===7)change(p,n>=3?{资金:15,开放度:5}:n===2&&a<2?{资金:10}:{})
   if(s.round===9)change(p,{民心:n>=3?10:n===2?5:0})
 })
 s.phase='report'
}
