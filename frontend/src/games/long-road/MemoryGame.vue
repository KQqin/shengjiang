<script setup>
import {memoryIcons} from './engine.js'
defineProps(['grid','find','chosen','ms'])
defineEmits(['guess'])
// 九张图块与弹窗共用原版小游戏总览。坐标以各块中心为基准，外框保持不动。
function icon(name){
 const i=memoryIcons.indexOf(name)
 if(i<0)return {} // 兼容已保存的文字版对局
 return {backgroundPosition: (44-[198,305,412][i%3])+'em '+(40-[634,734,834][Math.floor(i/3)])+'em'}
}
</script>

<template>
 <div class="recall" role="dialog" aria-label="记忆挑战">
  <button v-for="(name,i) in grid" :key="i" class="recall-tile"
    :style="{left:(67+i%3*107)+'em',top:(88+Math.floor(i/3)*100)+'em'}"
    :class="{covered:ms<=0&&!chosen.includes(i),picked:chosen.includes(i)}"
    :disabled="ms>0||chosen.includes(i)" :aria-label="ms>0||chosen.includes(i)?name:'位置 '+(i+1)"
    @click="$emit('guess',i)">
   <span v-if="ms<=0&&!chosen.includes(i)" class="hidden-face">?</span>
   <i v-else-if="memoryIcons.includes(name)" class="recall-art" :style="icon(name)"></i>
   <span v-else class="legacy">{{name}}</span>
  </button>
  <div v-if="ms>0" class="recall-timer" role="timer">
   <div class="count-ring" :style="{'--left':ms/5000*360+'deg'}"></div>
   <div class="seconds"><strong>{{Math.ceil(ms/1000)}}</strong>秒</div>
  </div>
  <div v-else class="recall-targets">
   <strong>找出这三个图案</strong>
   <div v-for="name in find" :key="name" class="target" :class="{found:chosen.includes(grid.indexOf(name))}">
    <i v-if="memoryIcons.includes(name)" class="recall-art" :style="icon(name)"></i>
    <span>{{name}}</span>
   </div>
   <small>已选 {{chosen.length}} / 3　顺序不限</small>
  </div>
 </div>
</template>

<style lang="scss">
.road .recall{
 font-size:.115cqw;position:relative;width:672em;height:423em;
 background:var(--road-sheet) -81em -499em / 1672em 941em;
 border-radius:42em;box-shadow:0 7em 18em #25120488;
 button.recall-tile{
  position:absolute;width:100em;height:94em;display:grid;place-items:center;
  margin:0;padding:0;border:0;border-radius:15em;box-shadow:none;background:transparent;
  &[disabled],&:disabled{opacity:1;filter:none}
  &.picked{box-shadow:0 0 0 3em #dc6416,0 3em 9em #ad541f70}
  &.covered:hover,&:focus-visible{box-shadow:0 0 0 3em #ffce64,0 2em 8em #d65a1e}
 }
 .recall-art,.hidden-face,.legacy{display:grid;place-items:center;width:88em;height:80em;border-radius:9em}
 .recall-art{background:var(--road-sheet) 0 0 / 1672em 941em}
 .legacy,.hidden-face{background:linear-gradient(#fff2db,#ffe5b9)}
 .legacy{font-size:2cqw;width:9.9cqw;height:9cqw;border-radius:1cqw}
 .hidden-face{font:900 6cqw/1 Georgia,serif;color:#ffe3a1;width:10.2cqw;height:9.4cqw;border-radius:1.1cqw;
  background:radial-gradient(ellipse at top,#199281,#00564c);text-shadow:0 .2cqw .2cqw #00332c;box-shadow:inset 0 0 .65cqw #002d29}
 .recall-timer{position:absolute;left:429em;top:98em;width:184em;height:184em}
 .count-ring{position:absolute;inset:3em;border-radius:50%;background:conic-gradient(#f12911,#b90802 var(--left),#ffe2ab var(--left));
  box-shadow:inset 0 1em 4em #a55e26,inset 0 -2em 4em #97341388}
 .seconds{position:absolute;inset:2.55cqw;display:flex;align-items:center;justify-content:center;gap:.5cqw;border-radius:50%;
  color:#4f210e;background:radial-gradient(#fff7eb,#ffebcc);box-shadow:0 0 .4cqw #893715,inset 0 .3cqw .7cqw #be853744;font:900 4.4cqw/1 'Microsoft YaHei',sans-serif}
 .seconds strong{font:900 9cqw/1 Arial}
 .recall-targets{position:absolute;left:385em;top:78em;width:267em;height:292em;display:flex;flex-direction:column;align-items:center;justify-content:center;
  background:#faead6;mask-image:linear-gradient(90deg,transparent,#000 7% 96%,transparent),linear-gradient(transparent,#000 5% 96%,transparent);mask-composite:intersect;padding:12em 0}
 .recall-targets strong{font-size:2.9cqw}
 .target{display:flex;align-items:center;width:167em;height:65em;justify-content:center;gap:10em}
 .target i{zoom:.78;border-radius:50%}
 .target span{font-size:2.4cqw}
 .target.found span{color:#13705b}
 .target.found span::after{content:' ✓';position:absolute}
 .recall-targets small{font-size:1.65cqw}
}
</style>
