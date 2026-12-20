// 《赶上这班船》 Run node compose.mjs to render the game cues.
// Sixteenth-note grid. The short-short-long order stamp returns in the finale.
import {writeFileSync} from 'node:fs'
const rate=24000, tau=2*Math.PI, {sin,exp}=Math
let seed=1220
const rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)
const cache=new Map()
function sample(kind,key,dur){
 const id=[kind,key,dur].join('/')
 if(cache.has(id))return cache.get(id)
 const hz=440*2**((key-69)/12),out=new Float32Array(Math.round(rate*dur))
 let prev=0,low=0
 for(let i=0;i<out.length;i++){
  const t=i/rate,w=tau*hz*t,n=rand()-.5
  low+=.58*(n-low)
  const bright=n-prev
  prev=n
  let v,attack=.003
  switch(kind){
   case 'kick':v=sin(tau*54*t+9*(1-exp(-49*t)))*exp(-12*t)+low*.32*exp(-140*t);break
   case 'snare':v=(.65*sin(184*tau*t)+.28*sin(337*tau*t))*exp(-32*t)+1.75*(n-low*.6)*exp(-21*t);break
   case 'hat':v=bright*exp(-5*t/dur);break
   case 'stamp':v=(sin(w)+.42*sin(1.53*w)+1.2*low)*exp(-62*t);break
   case 'scan':v=(sin(w)+.22*sin(2*w))*exp(-17*t);break
   case 'bass':v=(sin(w+.42*sin(w)*exp(-7*t))+.39*sin(2*w)+.12*sin(3*w))*exp(-3.5*t);break
   case 'keys':v=(sin(w+.78*exp(-7*t)*sin(2*w))+.25*sin(w*1.003))*exp(-4*t);attack=.009;break
   case 'mallet':v=(sin(w)+.38*sin(3.99*w)*exp(-24*t)+.11*sin(7.8*w)*exp(-44*t))*exp(-7*t);break
   case 'horn':v=(sin(w+.006*sin(32*t))+.48*sin(2*w)+.24*sin(3*w)+.1*sin(4*w)+.36*sin(w*1.005))*exp(-1.6*t);attack=.035;break
   case 'pluck':v=(sin(w)+.6*sin(2.003*w)+.33*sin(3*w)+.2*sin(4*w))*exp(-11*t);break
  }
  const release=Math.min(.07,dur*.35)
  out[i]=v*Math.min(1,t/attack)**.8*Math.min(1,(dur-t)/release)
 }
 cache.set(id,out)
 return out
}
function wav(track,path){
 const b=Buffer.alloc(44+track.length*2)
 b.write('RIFF');b.writeUInt32LE(b.length-8,4);b.write('WAVEfmt ',8)
 b.writeUInt32LE(16,16);b.writeUInt16LE(1,20);b.writeUInt16LE(1,22)
 b.writeUInt32LE(rate,24);b.writeUInt32LE(rate*2,28);b.writeUInt16LE(2,32)
 b.writeUInt16LE(16,34);b.write('data',36);b.writeUInt32LE(track.length*2,40)
 track.forEach((v,i)=>b.writeInt16LE(Math.round(29400*v),44+i*2))
 writeFileSync(path,b)
}
// Bass, chord tones and extensions. G major / E minor.
const chords={
 G:[43,55,59,62,69],D:[38,54,57,62,64],E:[40,55,59,64,66],C:[36,55,60,64,67],
 A:[33,57,60,64,67],B:[35,54,59,63,69],F:[38,55,57,62,66]
}
const calls=[
 [[0,71],[2,71],[5,74],[10,69],[12,67]],[[3,66],[6,69],[8,74]],
 [[0,76],[3,74],[6,71],[12,67]],[[2,69],[4,67],[8,64]],
 [[0,64],[2,67],[5,69],[10,72],[13,71]],[[0,67],[6,62],[8,67],[11,71]],
 [[2,69],[5,72],[8,76],[12,74]],[[0,69],[3,66],[6,62]]
]
function render(name,bars,bpm,sequence){
 const step=15/bpm, mix=new Float32Array(Math.round(rate*bars*16*step))
 const rush=name==='rush',port=name==='port',win=name==='sail',low=name==='wait'
 for(let bar=0;bar<bars;bar++){
  const k=bar%8,part=Math.floor(bar/8),[root,...notes]=chords[sequence[bar%sequence.length]]
  function hit(kind,j,p,gain,duration){
   const wave=sample(kind,p,duration)
   const start=Math.round(rate*((bar*16+j)*step+(j%2?.009:0)))
   const amp=gain*(.94+.1*rand())
   for(let i=0;i<wave.length;i++)mix[(start+i)%mix.length]+=wave[i]*amp
  }
  const sparse=low||(name==='dispatch'&&part===2)
  for(const j of sparse?[0,10]:rush?[0,4,8,12]:[0,6,10])hit('kick',j,0,.43,.32)
  for(const j of [4,12])hit(sparse?'stamp':'snare',j,79,.21,.21)
  for(let j=0;j<16;j+=sparse?4:2)hit('hat',j,0,j%4?.105:.048,j===14?.14:.075)
  if(k===7&&!sparse)for(const j of [13,14,15])hit('snare',j,0,.058+(j-13)*.034,.13)
  for(const j of sparse?[0,8]:[0,3,6,8,11,14]){
   const p=root+(j===3||j===11?12:j===6?7:0)
   hit('bass',j,p,j%4?.21:.33,j%4?.16:.32)
  }
  for(const j of sparse?[0,10]:k%2?[2,6,11,14]:[2,7,10]){
   for(let i=0;i<3;i++)hit('keys',j+i*.035,notes[i]+(part%2&&i===0?12:0),.083,sparse?.55:.21)
  }
  // Dockside conveyor and the answering scanner.
  if(port||rush||part===1||part===4){
   const pattern=rush?[0,2,4,6,8,10,12,14]:[0,3,6,9,12,14]
   pattern.forEach((j,i)=>hit('pluck',j,notes[[1,2,0,2,1,3,2,1][i]],.095,.21))
   if(port&&k%2===1){hit('scan',12,81,.056,.18);hit('scan',14,86,.05,.18)}
  }
  if(k%4===0||rush||port)for(const j of [0,2,5])hit('stamp',j,j===5?72:79,.105,.095)
  if(rush){
   for(const j of [0,4,8,12])hit('stamp',j,88,.08,.09)
   if(k%2===0)for(const j of [0,3,6])hit('horn',j,notes[1],.086,.19)
  }else if(port){
   if(k%2===0)for(const j of [0,2,5,10])hit('mallet',j,notes[j%3]+12,.16,.39)
  }else if(low){
   if(k%2===0)for(const j of [0,2,5])hit('keys',j,notes[j%3]+12,.125,.6)
  }else{
   const theme=win||part===0||part===3||part===5
   if(theme&&(part!==5||k<4)){
    for(const [j,p] of calls[k]){
     hit(win||part===3?'horn':'mallet',j,p,win?.127:.166,j>=8?.38:.245)
     if(win)hit('mallet',j,p+12,.065,.39)
    }
   }else if(k%2===1){
    for(const j of [2,5,8])hit('mallet',j,notes[j%4]+12,.14,.42)
   }
  }
 }
 const out=new Float32Array(mix.length)
 const delay=n=>mix[(n+mix.length)%mix.length]
 for(let i=0;i<mix.length;i++)out[i]=Math.tanh(1.5*(mix[i]+.09*delay(i-1151)+.067*delay(i-2081)+.042*delay(i-3671)))
 wav(out,new URL('../../static/tide/'+name+'.wav',import.meta.url))
 return out
}
const main=render('dispatch',48,120,'GDECCGAD')
const port=render('port',16,120,'EGCDFGAD')
const rush=render('rush',16,128,'EECDEACB')
const wait=render('wait',8,120,'ECGDEACD')
const sail=render('sail',16,120,'GDECCGAD')
if(process.argv[2]){
 const reel=[]
 for(const [cue,seconds] of [[main,16],[port,8],[rush,15],[sail,16]]){
  const length=seconds*rate
  for(let i=0;i<length;i++)reel.push(cue[i]*Math.min(1,i/100,(length-i)/(cue===sail?rate:1200)))
 }
 wav(reel,process.argv[2])
}
