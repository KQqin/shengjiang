import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {ref,computed} from 'vue'
import * as engine from '../src/games/tide/engine.js'
import test from 'node:test'
const {advance,atFork,fresh,score,teams,loss,globalFinish,globalStart,ranks}=engine
test('跨桥两向均为 6 步，到岸后不能立即折返',()=>{
 for(const dir of [1,-1]){
  const p={pos:dir===1?17:1,dir}
  for(let i=0;i<6;i++) advance(p)
  assert.equal(p.pos,dir===1?1:17);assert.equal(atFork(p),false)
  advance(p);assert.equal(p.pos,dir===1?2:18)
 }
})
test('起点、丰泽减灾和全局奖励只结算一次',()=>{
 const g=fresh()
 g.players.forEach((p,i)=>assert.equal(score(p),teams[i].base))
 assert.equal(loss(g.players[1],{tag:'灾害',delta:{物资:-15}},.25).物资,-3)
 for(const round of [2,6])for(let n=0;n<=4;n++){
  const a=fresh();a.round=round;globalStart(a);a.phase='vote'
  globalFinish(a);assert.equal(a.phase,'vote')
  a.answers=a.players.map((_,i)=>Number(i<n));globalFinish(a)
  assert.equal(a.phase,'report')
  const snap=JSON.stringify(a);globalFinish(a);assert.equal(JSON.stringify(a),snap)
  if(round===6){
   assert.equal(a.boxes,80+n*5);assert.equal(a.ending,n===4?'full':n>=2?'part':'low')
  }
  a.players.forEach((p,i)=>{
    const b=a.before[i],help=i<n
    assert.equal(p.资金-b.资金,round===2?(help&&n<3?5:15):n===4?10:help?0:20)
    assert.equal(p.开放度-b.开放度,round===2?(help&&n>=3?5:0):n===4?10:n>=2?5:0)
    assert.equal(p.民心-b.民心,round===6&&help?2:0)
  })
 }
})
test('共享事件不重复，四张一组覆盖四种玩法，初始同分并列',()=>{
 const s=fresh()
 assert.equal(new Set(s.deck.map(e=>e.id)).size,24)
 for(let i=0;i<24;i+=4)assert.equal(new Set(s.deck.slice(i,i+4).map(e=>e.mini)).size,4)
 assert.ok(ranks(s).every(p=>p.rank===1))
})
// 读取实际组件逻辑，跳过浏览器计时器与资源预加载，按阶段推进模拟时钟。
const script=readFileSync(new URL('../src/games/tide/Tide.vue',import.meta.url),'utf8')
const body=script.slice(script.indexOf('const root='),script.indexOf('for(const file of')).replace(/^watch\(.*$/m,'')
const bindings={...engine,music:ref(null),ref,computed,artReady:ref(true),localStorage:{getItem:()=>null}}
const app=Function(...Object.keys(bindings),body+';return {game,resume,start,route,tick,roll,show,collect,reveal,play,guess,toss,duel,stop,apply,begin,nextRound,end,move,use,inspect,action,valid,quote,trade,land}')
test('模拟 100 局，每局 24 次行动，两次全局、四次免费抽卡',()=>{
 for(let seed=1;seed<=100;seed++){
  let rng=seed
  const a=app(...Object.values(bindings)),order=[],events=[],bonus=[]
  a.start();const g=a.game()
  for(let n=0;g.phase!=='finish';n++){
   assert.ok(n<1500,JSON.stringify([seed,g.phase,g.round,g.who,a.action().hand,order.length,g.used]))
   const p=a.action()
   switch(g.phase){
    case 'ready':
      if(!g.used){
       order.push(g.who)
       if(p.hand.length&&seed%2===0){a.inspect(0);break}
      }
      a.roll();break
    case 'item':{
      const t=g.players.find(a.valid)
      if(['互动','干扰'].includes(g.card.kind)){if(t)a.use(t);else a.roll()}else a.use()
      break
    }
    case 'navigate':a.move(3);break
    case 'fork':a.route((rng++%2)===0);break
    case 'draw':if(g.bonus){assert.equal(g.round,4);bonus.push(g.who)};a.reveal(1);break
    case 'collect':a.collect(0);break
    case 'supply':a.apply('补给',{物资:15});break
    case 'mini':a.play();break
    case 'timing':a.stop();break
    case 'opponent':a.duel(g.players[(g.who+1)%4]);break
    case 'duel':if(g.tie)a.duel(g.players[g.target],g.via);a.toss(1);a.toss(0);a.tick(2500);break
    case 'memory':a.tick(5100);[0,1,2].forEach(a.guess);break
    case 'wheel':a.show('wheel',{win:seed%8,ms:100});a.tick(200);break
    case 'decision':a.apply('剧情',engine.cost(p,g.event.choices[0]));break
    case 'hazard':a.roll('rescue');break
    case 'rescueResult':a.apply('自救',loss(p,g.event.choices[0]));break
    case 'invest':a.roll('invest');break
    case 'auction':a.quote(p,5);a.tick(16000);break
    case 'trade':a.tick(31000);break
    case 'story':events.push(g.round);a.show('countdown',{ms:15000});a.tick(14999);assert.equal(g.phase,'countdown');a.tick(1);assert.equal(g.phase,'vote');break
    case 'vote':g.answers=[0,1,1,0];globalFinish(g);break
    case 'report':g.round===6?a.show('finish'):a.nextRound();break
    case 'message':g.after==='ready'?a.show('ready'):a.end();break
    default:a.tick(10000)
   }
  }
  assert.deepEqual(order,Array.from({length:24},(_,i)=>i%4))
  assert.deepEqual(events,[2,6]);assert.deepEqual(bonus,[0,1,2,3])
  assert.ok(ranks(g).every(t=>Number.isFinite(t.end)&&t.hand.length<=2))
 }
})



test('迷雾只影响下一次移动，且同一轮不重复干扰',()=>{
 const a=app(...Object.values(bindings));a.start()
 const g=a.game(),t=g.players[1]
 g.players[0].hand=[engine.pool.items.find(x=>x.id==='T13')]
 a.inspect(0);a.use(t)
 assert.equal(a.valid(t),false);a.end();a.move(7)
 assert.equal(g.remaining,4);assert.equal(t.fog,'');assert.equal(t.hits.length,1)
 assert.equal(t.hits[0].pending,false)
})
test('竞拍领先方不可加价，截止后只向获胜者扣款一次',()=>{
 const a=app(...Object.values(bindings));a.start()
 const g=a.game(),[p,t]=g.players
 a.show('auction',{ms:15000,leader:-1,price:0,prices:[0,0,0,0]})
 a.quote(p,10);a.quote(p,10);assert.equal(g.price,10)
 a.quote(t,5);a.tick(16000);a.tick(16000)
 assert.equal(t.资金,30);assert.equal(t.物资,105);assert.equal(p.资金,90)
})
test('四队按增量排名，临海、砺川、启明、丰泽',()=>{
 const g=fresh()
 const data=[[145,90,75,95,65,80],[110,100,70,65,70,90],[135,130,65,70,60,75],[100,90,70,65,95,85]]
 g.players.forEach((p,i)=>engine.attrs.forEach((k,j)=>p[k]=data[i][j]))
 assert.deepEqual(ranks(g).map(t=>[t.name,t.gain]),[['临海',29.5],['砺川',22.5],['启明',21.25],['丰泽',20.5]])
})

test('幸运转盘再次命中再转一次时只补偿一次，末轮抽道具折算资金',()=>{
 for(const round of [1,10]){
  const a=app(...Object.values(bindings))
  a.start()
  const g=a.game(),p=a.action(),before=p.资金
  g.round=round
  a.show('wheel',{again:false,win:7,ms:3600})
  a.tick(3600)
  assert.equal(g.again,true)
  assert.equal(g.win,-1)
  assert.equal(p.资金,before)
  a.show('wheel',{win:round===10?6:7,ms:3600})
  a.tick(2600)
  assert.equal(p.资金,before)
  a.tick(1000)
  a.tick(100)
  assert.equal(p.资金,before+10)
 }
})

test('九宫格锁定五秒，重复点击无效，按命中数结算物资',()=>{
 for(let hits=0;hits<=3;hits++){
  const a=app(...Object.values(bindings))
  a.start()
  const g=a.game(),p=a.action(),before=p.物资
  a.show('mini',{mini:2})
  a.play()
  assert.deepEqual(new Set(g.grid),new Set(engine.memoryIcons))
  assert.equal(new Set(g.find).size,3)
  a.tick(4999)
  a.guess(0)
  assert.equal(g.chosen.length,0)
  a.tick(1)
  const indices=g.grid.map((_,i)=>i),match=i=>g.find.includes(g.grid[i])
  const selections=[...indices.filter(match).slice(0,hits),...indices.filter(i=>!match(i)).slice(0,3-hits)]
  a.guess(selections[0])
  a.guess(selections[0])
  assert.equal(g.chosen.length,1)
  selections.slice(1).forEach(a.guess)
  assert.equal(p.物资,before+[0,5,10,20][hits])
 }
})

test('旧九宫格存档迁移保留目标位置，图集就绪前不消耗记忆时间',()=>{
 const grid=['礼盒','太阳','稻穗','火车','小巴','雨伞','书本','金币','货轮']
 const saved={...fresh(),phase:'memory',grid,chosen:[],find:[grid[6],grid[2],grid[4]],ms:0}
 const ready=ref(false)
 const a=app(...Object.values({...bindings,artReady:ready,localStorage:{getItem:()=>JSON.stringify(saved)}}))
 a.resume()
 const g=a.game()
 assert.deepEqual(g.find.map(x=>g.grid.indexOf(x)),[6,2,4])
 assert.deepEqual(new Set(g.grid),new Set(engine.memoryIcons))
 a.tick(6000)
 assert.equal(g.ms,5000)
 ready.value=true
 a.tick(5000)
 assert.equal(g.ms,0)
})

test('棋盘 37 个点位均在画面内，桥面从左向右连接两个桥头',async()=>{
 const {spaces,tileStyle}=await import('../src/games/long-road/board.js')
 assert.equal(spaces.length,engine.nodes.length)
 for(const n of engine.nodes){
  const style=tileStyle(n)
  const [x,y,angle]=spaces[n.id-1],t=angle*Math.PI/180
  const w=parseFloat(style.width)*16.72,h=parseFloat(style.height)*9.41
  const dx=(w*Math.abs(Math.cos(t))+h*1.22*Math.abs(Math.sin(t)))/2
  const dy=(h*Math.abs(Math.cos(t))+w*.82*Math.abs(Math.sin(t)))/2
  assert.ok(x>dx&&x+dx<1672&&y>dy&&y+dy<941,'棋格 '+n.id)
 }
 const route=[17,33,34,35,36,37,1].map(i=>spaces[i-1])
 for(let i=1;i<route.length;i++){
  assert.ok(route[i][0]>route[i-1][0]&&route[i][1]<route[i-1][1])
 }
})

test('限时竞拍可跨过 30，暂停及截止后均不能改价',()=>{
 const a=app(...Object.values(bindings));a.start()
 const g=a.game(),[p,t]=g.players
 a.show('auction',{ms:15000,leader:-1,price:0,prices:[0,0,0,0],paused:false})
 for(const bidder of [t,p,t])a.quote(bidder,10)
 g.paused=true
 a.quote(p,10);a.tick(16000)
 assert.equal(g.price,30);assert.equal(g.ms,15000)
 g.paused=false
 a.tick(14999);a.quote(p,10)
 assert.equal(g.price,40);assert.equal(g.phase,'auction')
 a.tick(1);a.quote(g.players[2],5)
 assert.equal(g.phase,'message');assert.equal(g.price,40)
 assert.equal(p.资金,50);assert.equal(t.资金,45)
})

test('竞拍只能使用本队现有资金，可报出恰好等于余额的价格',()=>{
 const a=app(...Object.values(bindings));a.start()
 const g=a.game(),[p,t]=g.players
 a.show('auction',{ms:1000,leader:p.id,price:40,prices:[40,0,0,0],paused:false})
 a.quote(t,10)
 assert.equal(g.price,40);assert.equal(g.leader,p.id)
 a.quote(t,5)
 assert.equal(g.price,t.资金);assert.equal(g.leader,t.id)
 assert.equal(g.phase,'auction')
 a.quote(p,10);a.tick(1000)
 assert.equal(g.price,55);assert.equal(p.资金,35);assert.equal(t.资金,45)
})

test('终局由榜尾向上逐档揭晓，包含并列和全员并列',()=>{
 for(const [order,expected] of [[[1,2,3,4],[1,2,3,4]],[[1,1,3,4],[1,2,4]],[[1,2,3,3],[2,3,4]],[[1,1,1,1],[4]]]){
  let count=0
  for(const n of expected){
   count=engine.revealCount(order.map(rank=>({rank})),count)
   assert.equal(count,n)
  }
 }
})

test('24 张事件卡均有对应的 1920 × 1080 大屏原图',()=>{
 for(const e of fresh().deck){
  const png=readFileSync(new URL('../src/static/tide/events/'+e.id+'.png',import.meta.url))
  assert.equal(png.readUInt32BE(16),1920,e.id)
  assert.equal(png.readUInt32BE(20),1080,e.id)
 }
})
import {cueFor,loopCue} from '../src/games/tide/score.js'
test('配乐跟随港口、抢运和结局，掷骰不换曲',()=>{
 const track=(round,phase,ending)=>cueFor({round,phase,ending})
 assert.equal(track(1,'intro'),'dispatch')
 assert.equal(track(2,'story'),'port')
 assert.equal(track(3,'rolling'),'dispatch')
 assert.equal(track(5,'walk'),'dispatch')
 assert.equal(track(6,'countdown'),'rush')
 assert.equal(track(6,'ending','low'),'wait')
 assert.equal(track(6,'ending','part'),'dispatch')
 assert.equal(track(6,'ending','full'),'sail')
 assert.equal(track(6,'award','low'),'sail')
 for(const name of ['dispatch','port','rush','wait','sail']){
  const data=readFileSync(new URL('../src/static/tide/'+name+'.wav',import.meta.url))
  assert.equal(data.toString('ascii',0,4),'RIFF')
  assert.equal(data.readUInt32LE(40),data.length-44)
  assert.ok(data.readUInt32LE(40)/data.readUInt32LE(28)>=15)
 }
})

test('每个剧情环节持续循环，停留、录入、结算都不重置音轨',()=>{
 const changes=[]
 const player={
   getAttribute(){return changes.at(-1)},
   set src(value){changes.push(value);this.currentTime=0}
 }
 function check(round,phases,track,ending){
   for(const phase of phases){
     const name=cueFor({round,phase,ending})
     assert.equal(name,track)
     loopCue(player,name)
     player.currentTime=12
     loopCue(player,name)
     assert.equal(player.loop,true)
     assert.equal(player.currentTime,12)
   }
 }
 const event=['story','countdown','vote','report']
 check(2,['ready','walk','mini'],'dispatch')
 check(2,event,'port')
 for(let round=3;round<=6;round++)check(round,['ready','rolling','auction','trade','memory'],'dispatch')
 check(6,event,'rush')
 check(6,['ending','finish','ranking'],'wait','low')
 check(6,['award','review','closing'],'sail')
 assert.deepEqual(changes,['dispatch','port','dispatch','rush','wait','sail'].map(n=>'/static/tide/'+n+'.wav'))
})
