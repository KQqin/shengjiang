<script setup>
import {computed} from 'vue'
import {teams,attrs,colors} from './engine.js'
const props=defineProps(['phase','players','results','revealed'])
defineEmits(['reveal','page','exit'])
const winners=computed(()=>props.results.filter(t=>t.rank===1))
const ordinal=n=>'第'+'〇一二三四'[n]+'名'
const next=computed(()=>props.results[3-props.revealed])
const signed=n=>(n>0?'+':'')+n.toFixed(2)
const hue=id=>[0,-120,169,63][id]+'deg'
const rows=[208,290,369,444]
const columns=[225,403,580,758,946]
const lines=[206,249,291,333,375,417,465]
function rect(x,y,w,h){
 return {left:x+'em',top:y+'em',width:w+'em',height:h+'em'}
}
</script>

<template>
 <div class="finale" :class="'end-'+phase">
  <template v-if="phase!=='award'">
   <div class="live-stamp"><b>本局成绩</b></div>
  </template>
  <template v-if="phase==='finish'">
   <div role="table" aria-label="第十轮建设成果">
    <div v-for="(k,r) in attrs" :key="k" role="row">
     <div v-for="(p,c) in players" :key="p.id" role="cell" class="result-cell" :class="{warm:r%2}"
       :aria-label="p.name+k+p[k]" :style="rect(columns[c]+1,lines[r]+1,columns[c+1]-columns[c]-2,lines[r+1]-lines[r]-2)">
      <b>{{p[k]}}</b>
     </div>
    </div>
   </div>
   <button class="end-key forward overview-next" @click="$emit('reveal')"><span>{{revealed?'查看排名':'揭晓'+ordinal(next.rank)}}</span></button>
  </template>
  <template v-else-if="phase==='ranking'">
   <div v-for="(p,i) in results" :key="i" class="standing" :class="'place'+(i+1)" :style="rect(0,rows[i],1000,0)">
    <div class="row-fill"></div>
    <div v-if="p.rank!==i+1 && i>=4-revealed" class="tied-place"><b>并列{{ordinal(p.rank)}}</b></div>
    <div v-if="i>=4-revealed" class="announced">
     <div class="team-bus" :style="{backgroundPosition:'-262em -'+(rows[[0,3,1,2][p.id]]-35)+'em'}" :aria-label="p.name"></div>
     <div class="points base"><b>{{teams[p.id].base.toFixed(2)}}</b></div>
     <div class="points total"><b>{{p.end.toFixed(2)}}</b></div>
     <div class="points gain" :class="{negative:p.gain<0}"><b>{{signed(p.gain)}}</b></div>
    </div>
    <div v-else class="unannounced"><b>待揭晓</b></div>
   </div>
   <button class="end-key back rank-back" @click="$emit('page','finish')"><span>查看建设成果</span></button>
   <button class="end-key forward rank-next" @click="next?$emit('reveal'):$emit('page','award')"><span>{{next?'揭晓'+ordinal(next.rank):'进入颁奖'}}</span></button>
  </template>
  <template v-else>
   <div v-if="winners.length>1 || winners[0].id!==0" class="champion-title" :class="'count'+winners.length">
    <b>{{winners.map(t=>t.name).join(' · ')}}代表团</b>
   </div>
   <div class="champion-score" :style="{'--team':colors[winners[0].id]}"><b>综合分增长 {{winners[0].gain.toFixed(2)}} 分</b></div>
   <template v-if="winners.length===1">
    <div class="champion-paint" :style="{filter:'hue-rotate('+hue(winners[0].id)+')'}"></div>
   </template>
   <div v-else class="joint">
    <div v-for="p in winners" :key="p.id" class="joint-bus" :style="{backgroundPosition:(p.id%2)*100+'% '+Math.floor(p.id/2)*100+'%'}"></div>
   </div>
   <button class="end-key back award-back" @click="$emit('page','ranking')"><span>查看排名</span></button>
   <button class="end-key forward award-exit" @click="$emit('exit')"><span>返回课件</span></button>
  </template>
 </div>
</template>

<style lang="scss">
/* 所有坐标都基于同一张 1000 × 563 设计画布，随课件等比缩放。 */
.road .finale{
 position:absolute;inset:0;font-size:.1cqw;color:#43190d;text-align:center;
 background-color:#fff1dd;background-size:100% 100%;font-family:'STZhongsong','SimSun',serif;
 &.end-finish{background-image:url('/static/long-road/finish.png')}
 &.end-ranking{background-image:url('/static/long-road/ranking.png')}
 &.end-award{background-image:url('/static/long-road/award.png')}
 .live-stamp,.result-cell,.points,.unannounced,.tied-place,.champion-title,.champion-score{
  position:absolute;display:grid;place-items:center;line-height:1;white-space:nowrap
 }
 .live-stamp{left:840em;top:29em;width:112em;height:26em;border-radius:18em;background:linear-gradient(#fff8dc,#ffe5a6)}
 .live-stamp b{font-size:1.86cqw}
 .result-cell{background:linear-gradient(112deg,#fff6e4,#ffefd6)}
 .result-cell.warm{background:linear-gradient(112deg,#ffe8c3,#ffe1b1)}
 [role=row]:last-child .result-cell:last-child{border-bottom-right-radius:21em}
 .result-cell b,.points b{font:700 3.95cqw/1 'Times New Roman',serif}
 .standing,.row-fill,.team-bus,.champion-paint,.joint{position:absolute}
 .place1{--fill:linear-gradient(#fff6a2,#fffac3 26%,#ffdf48 84%,#ffbf13)}
 .place2{--fill:linear-gradient(#e2e4ed,#faf9f8 28%,#c3c8d5 85%,#a7adbb)}
 .place3{--fill:linear-gradient(#ffdec4,#ffece0 30%,#ffbc8c 85%,#f4a365)}
 .place4{--fill:linear-gradient(#fff5de,#fff4d9 26%,#ffe4af)}
 .row-fill{left:248em;right:56em;top:-30em;height:60em;background:var(--fill);border-radius:0 14em 14em 0}
 .row-fill:before{content:'';position:absolute;left:38em;width:67em;top:-5em;height:9em;background:linear-gradient(#fff4dc,#fffefa 36%,transparent 40%),var(--fill)}
 .place1 .row-fill{top:-35em;height:70em}
 .place2 .row-fill,.place3 .row-fill{top:-32em;height:64em}
 .place4 .row-fill{top:-28em;height:56em}
 .tied-place{left:53em;width:195em;height:60em;top:-30em;background:var(--fill);border-radius:14em 0 0 14em}
 .tied-place b{font-size:2.9cqw}
 .unannounced{left:248em;top:-26em;width:694em;height:52em}
 .unannounced b{font-size:2.6cqw;letter-spacing:.23em;color:#80583d}
 .announced{animation:result-show .38s ease-out}
 .team-bus{left:261em;top:-35em;width:193em;height:70em;background:url('/static/long-road/ranking.png') no-repeat;background-size:1000em 563em;clip-path:polygon(3% 89%,4% 51%,8% 29%,14% 25%,16% 14%,23% 9%,25% 2%,35% 2%,39% 11%,41% 21%,45% 39%,53% 34%,87% 34%,95% 39%,99% 52%,99% 79%,94% 92%,85% 96%,49% 96%,44% 90%,31% 90%,29% 100%,20% 100%,18% 95%,9% 96%)}
 .points{height:46em;top:-23em;border-left:1em solid #99602885;width:150em}
 .base{left:475em}.total{left:625em;width:146em}.gain{left:771em;width:173em;color:#08781a}
 .gain b{font-size:4.25cqw}.negative{color:#ac2519}
 button.end-key{position:absolute;margin:0;padding:0;min-width:0;border:0;border-radius:40em;box-shadow:none;scale:1;font-size:inherit;
  &:hover,&:focus-visible{filter:brightness(1.13);box-shadow:0 0 10em #ffc037}
  span{font:900 3.1cqw/1 'STZhongsong','SimSun',serif;letter-spacing:.04em}
 }
 .forward{background:linear-gradient(#ff3a18,#d50000 37%,#aa0000 82%,#d60b00);color:#fffbe5;text-shadow:0 1em 2em #780900}
 .back{background:linear-gradient(#fffdf5,#ffe4b3 80%,#ffcb77);color:#441d10}
 .overview-next{left:659em;top:482em;width:285em;height:48em}
 .rank-next{left:578em;top:492em;width:275em;height:44em}
 .rank-back{left:151em;top:493em;width:244em;height:44em}
 .rank-back span,.award-back span,.award-exit span{font-size:2.85cqw}
 .champion-title{top:56em;left:0;width:100%;height:108em;background:linear-gradient(90deg,transparent 17%,#ffb0a1 26%,#ffc38c 52%,#ffab90 73%,transparent 83%);mask-image:linear-gradient(transparent,#000 10%,#000 90%,transparent)}
 .champion-title b{font:900 9cqw/1 KaiTi,'STKaiti',serif;letter-spacing:.04em;background:linear-gradient(#fff 27%,#fff8d6 56%,#ffc332 92%);background-clip:text;-webkit-text-fill-color:transparent;filter:drop-shadow(0 -.1cqw .06cqw #67210b) drop-shadow(.12cqw 0 #67210b) drop-shadow(-.12cqw 0 #67210b) drop-shadow(0 .32cqw #722003) drop-shadow(0 .25cqw .25cqw #40102b)}
 .count2 b{font-size:7.5cqw}.count3 b{font-size:6.4cqw}.count4 b{font-size:5.3cqw}
 .champion-score{left:330em;top:159em;width:340em;height:38em;background:linear-gradient(#16386c,var(--team),#102a50);border-radius:30em;color:#fff9eb;text-shadow:0 2em 2em #031938}
 .champion-score b{font-size:2.72cqw}
 .champion-paint{inset:0;background:url('/static/long-road/award.png') center/100% 100%;mask:url('/static/long-road/paint-mask.svg') center/100% 100% no-repeat}
 .joint{left:270em;top:202em;width:282em;height:214em;display:flex;align-items:center;justify-content:center;flex-wrap:wrap;background:linear-gradient(#ffd29c,#ffeed1,#f4a65a);border:3em solid #ffd477;border-radius:30em}
 .joint-bus{width:48%;height:48%;background:url('/static/long-road/cars.png') center/200% 200%}
 .award-back{left:248em;top:495em;width:227em;height:47em}
 .award-exit{left:522em;top:495em;width:229em;height:47em}
}
@keyframes result-show{from{opacity:0;transform:translateY(8em)}to{opacity:1;transform:translateY(0)}}
</style>
