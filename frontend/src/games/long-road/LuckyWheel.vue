<script setup>
import {computed} from 'vue'
import {pool} from './engine.js'
const props=defineProps(['win','again','round','team','ms'])
defineEmits(['spin'])
// 原稿的十二点是两格的分界线，顺时针第一格为资金。
const angle=computed(()=>props.win<0 ? 0 : 1440-(props.win+.5)*360/pool.wheel.length)
const result=computed(()=>props.win===6&&props.round===10 || props.win===7&&props.again
  ? '资金 +10' : pool.wheel[props.win])
</script>

<template>
 <div class="lucky" role="dialog" aria-label="幸运转盘">
  <div class="wheel-face" aria-hidden="true">
   <div class="rotor" :class="{wheelTurning:win>=0}" :style="{transform:'rotate('+angle+'deg)'}">
    <div class="paint"></div>
   </div>
  </div>
  <div class="needle" aria-hidden="true"></div>
  <div class="wheel-team">第 {{round}} 轮<br>{{team}}代表团</div>
  <button class="spin-action" :disabled="win>=0" :aria-label="again?'再转一次':'开始转动'" @click="$emit('spin')">
   <span v-if="again||win>=0" aria-live="polite">{{win<0?'再转一次':ms>1000?'转动中…':result}}</span>
  </button>
 </div>
</template>

<style lang="scss">
/* 以原稿右下角为坐标系。将椭圆盘面还原为圆形后旋转，再投影回金框内。 */
.road .lucky {
 font-size:.115cqw;position:relative;width:672em;height:423em;
 background:var(--road-sheet) -918em -499em / 1672em 941em;
 border-radius:42em;box-shadow:0 7em 18em #25120488;
 .wheel-face,.rotor,.paint,.needle{position:absolute;pointer-events:none}
 .wheel-face{left:189em;top:69em;width:284em;height:284em;transform:scaleY(.90141)}
 .rotor{inset:0;overflow:hidden;border-radius:50%}
 .wheelTurning{transition:transform 2.6s cubic-bezier(.14,.62,.15,1)}
 .paint{top:14em;width:284em;height:256em;background:var(--road-sheet) -1107em -582em / 1672em 941em;transform:scaleY(1.109375)}
 /* 补齐被原图指针挡住的两块色面，指针单独固定在外圈。 */
 .paint::before{content:'';position:absolute;left:122em;top:0;width:40em;height:35em;
  background:linear-gradient(90deg,#7c3296,#80349c 46%,#ffdb77 48% 50%,#dd6104 53%,#ee7404);
  clip-path:polygon(0 0,100% 0,56% 100%,44% 100%)}
 .needle{left:308em;top:62em;width:47em;height:50em;background:var(--road-sheet) -1226em -561em / 1672em 941em;
  clip-path:polygon(0 0,100% 0,53% 100%,46% 100%);filter:drop-shadow(0 2em 2em #512200)}
 .wheel-team{position:absolute;top:50%;width:27%;text-align:center;color:#895024;font:600 1.6cqw/1.65 'Microsoft YaHei',sans-serif;transform:translateY(-50%)}
 button.spin-action{position:absolute;left:201em;top:348em;width:268em;height:61em;display:grid;place-items:center;
  padding:0;margin:0;border:none;border-radius:40em;background:var(--road-sheet) -1119em -847em / 1672em 941em;box-shadow:none;
  &:disabled,&[disabled]{opacity:1;filter:none}
  &:hover,&:focus-visible{filter:brightness(1.12);box-shadow:0 0 10em #ffaf34}
  span{display:grid;place-items:center;width:27cqw;height:5.4cqw;border-radius:5cqw;background:linear-gradient(#ff4932,#ac0805 50%,#870000);color:#fff9e6;font:900 3.3cqw/1 'Microsoft YaHei',sans-serif;text-shadow:0 .13cqw .2cqw #601809}
 }
}
</style>
