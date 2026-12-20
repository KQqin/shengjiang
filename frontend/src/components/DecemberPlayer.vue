<script setup>
import { computed, defineAsyncComponent, h, onMounted, onUnmounted, ref, watch } from 'vue'
const Tide = defineAsyncComponent(() => import('../games/tide/Tide.vue'))
const gaming = ref(false)
import { onHide, onShow } from '@dcloudio/uni-app'
import { courseContent } from '../data/course-content.js'

const course = courseContent[12]
const props = defineProps({ fullscreen: Boolean })
const emit = defineEmits(['back', 'toggle'])
const index = ref(0)
const slide = computed(() => course.sections[index.value])
const count = computed(() => course.sections.length)
const collapsed = ref(false)
const visible = ref(false)
const playing = ref(false)
const number = n => String(n).padStart(2, '0')
const paths = {
  back: 'M20 12H4m7-7-7 7 7 7',
  panel: 'M3 4h18v16H3zM9 4v16',
  prev: 'm15 5-7 7 7 7',
  next: 'm9 5 7 7-7 7',
  expand: 'M4 10V4h6m4 0h6v6M4 14v6h6m4 0h6v-6',
  shrink: 'M10 4v6H4m10-6v6h6M4 14h6v6m4 0v-6h6',
  play: 'M6 4v16l13-8Z',
}
const Icon = ({ name }) => h('svg', {
  viewBox: '0 0 24 24', width: 20, height: 20, fill: 'none', stroke: 'currentColor',
  'stroke-width': 1.7, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'aria-hidden': true,
}, [h('path', { d: paths[name] })])

// 使用原生播放器，避免视频操作冒泡到课件翻页区。
const movie = ref(null)
const VideoPlayer = () => h('video', {
  ref: movie, src: slide.value.video, autoplay: true, controls: true, playsinline: true,
  onEnded: stopVideo, style: 'width:100%;height:100%;object-fit:contain',
})
function stopVideo() {
  if (movie.value && document.fullscreenElement === movie.value) document.exitFullscreen().catch(() => {})
  movie.value?.pause()
  playing.value = false
}
function jump(page) {
  if (page < 0 || page >= count.value) return
  stopVideo()
  index.value = page
}
function step(delta) {
  if (!playing.value) jump(index.value + delta)
}
function keys(e) {
  if (gaming.value) return
  if (e.ctrlKey || e.altKey || e.metaKey || e.isComposing) return
  if (e.key === 'Escape' && props.fullscreen) {
    emit('toggle')
    return
  }
  if (e.key.toLowerCase() === 'f' && !e.repeat) {
    e.preventDefault()
    emit('toggle')
    return
  }
  if (playing.value) return
  const delta = { ArrowLeft: -1, PageUp: -1, ArrowRight: 1, PageDown: 1, ' ': 1 }[e.key]
  if (delta) {
    e.preventDefault()
    step(delta)
  }
}
let timer
function reveal(e) {
  if (!props.fullscreen || playing.value) return
  if (e.clientY < window.innerHeight - 84 && !visible.value) return
  visible.value = true
  clearTimeout(timer)
  timer = setTimeout(() => { visible.value = false }, 3000)
}
watch(() => props.fullscreen, () => { visible.value = false })
function listen() {
  if (typeof window !== 'undefined') window.addEventListener('keydown', keys)
}
function cleanup() {
  if (typeof window !== 'undefined') window.removeEventListener('keydown', keys)
  clearTimeout(timer)
  stopVideo()
}
onMounted(listen)
onShow(listen)
onHide(cleanup)
onUnmounted(cleanup)
</script>

<template>
  <Tide v-if="gaming" @exit="gaming = false" />
  <view v-else class="dec-player" :class="{ presenting: fullscreen }" @mousemove="reveal">
    <view v-if="!collapsed && !fullscreen" class="directory">
      <button class="back" @click="stopVideo(); emit('back')"><Icon name="back" />返回首页</button>
      <view class="heading">十二月主题党日</view>
      <view class="motto">守初心 · 强本领 · 担使命</view>
      <view class="chapters">
        <button v-for="(chapter, n) in course.chapters" :key="chapter.start"
          class="chapter" :class="{ current: slide.chapter === n }"
          :aria-current="slide.chapter === n ? 'step' : undefined" @click="jump(chapter.start)">
          <text class="ordinal">{{ number(n + 1) }}</text>{{ chapter.title }}
        </button>
      </view>
    </view>
    <view class="screen">
      <view class="canvas" @click="step(1)" @contextmenu.prevent="step(-1)">
        <view class="frame">
          <template v-for="(item, n) in course.sections" :key="item.src">
            <img v-if="Math.abs(index - n) <= 1" :src="item.src" :alt="item.alt"
              :aria-hidden="index !== n" class="picture" :class="{ shown: index === n }" draggable="false" />
          </template>
          <button v-if="!playing && slide.video" class="play" aria-label="播放视频" :style="slide.play ? { left: slide.play.x, top: slide.play.y } : undefined" @click.stop="playing = true" @contextmenu.stop.prevent>
            <Icon name="play" />
          </button>
          <button v-else-if="index === count - 1" class="launch-road" @click.stop="gaming = true">开始游戏　›</button>
        </view>
        <view v-if="playing" class="movie" @click.stop @contextmenu.stop>
          <VideoPlayer />
          <button class="return" @click.stop="stopVideo"><Icon name="back" />返回课件</button>
        </view>
      </view>
      <view class="controls" :class="{ hidden: fullscreen && (!visible || playing) }">
        <view class="track"><view class="progress" :style="{width: (index + 1) / count * 100 + '%'}" /></view>
        <view>
          <button v-if="!fullscreen" @click="collapsed = !collapsed">
            <Icon name="panel" />{{ collapsed ? '展开目录' : '收起目录' }}
          </button>
        </view>
        <view class="pagination">
          <button aria-label="上一页" title="上一页" :disabled="index === 0" @click="jump(index - 1)"><Icon name="prev" /></button>
          <view class="counter" aria-live="polite">{{ number(index + 1) }}<text> / </text>{{ number(count) }}</view>
          <button aria-label="下一页" title="下一页" :disabled="index === count - 1" @click="jump(index + 1)"><Icon name="next" /></button>
        </view>
        <button class="expand" @click="emit('toggle')">
          <Icon :name="fullscreen ? 'shrink' : 'expand'" />{{ fullscreen ? '退出全屏' : '全屏放映' }}
        </button>
      </view>
    </view>
  </view>
</template>

<style lang="scss">
.dec-player {
  --ink: #332b27;
  --accent: #a62b24;
  --line: #e8ded1;
  position: fixed;
  inset: 0;
  display: flex;
  height: 100vh;
  height: 100dvh;
  background: #f8f5ef;
  color: var(--ink);
  font-family: "Microsoft YaHei", sans-serif;
  user-select: none;
  overflow: hidden;
  button, uni-button {
    display: flex;
    gap: 9px;
    align-items: center;
    padding: 0 12px;
    margin: 0;
    height: 38px;
    background: transparent;
    color: inherit;
    border: 0;
    border-radius: 5px;
    font: 15px/1.4 "Microsoft YaHei",sans-serif;
    cursor: pointer;
    white-space: nowrap;
    transition: background .18s, color .18s;
    &::after { border: 0; }
    &:hover { background: #f5e5df; color: var(--accent); }
    &:active { background: #edd4cb; }
    &[disabled] { opacity: .3; cursor: default; background: transparent; color: inherit; }
  }
  .directory {
    width: clamp(220px,17vw,260px);
    flex: none;
    box-sizing: border-box;
    border-right: 1px solid var(--line);
    overflow: auto;
    padding: 18px 18px 24px;
    background: #faf7f1 url("data:image/svg+xml,%3Csvg viewBox='0 0 170 170' width='170' height='170' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='p'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.77' numOctaves='3'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' opacity='.045' filter='url(%23p)'/%3E%3C/svg%3E");
  }
  .back { color: #78665b; padding: 0 6px; font-size: 14px; }
  .heading {
    font: bold clamp(23px,1.75vw,27px)/1.4 'Songti SC', SimSun, serif;
    margin: clamp(16px,4vh,54px) 0 8px;
    text-align: center;
    letter-spacing: .05em;
    color: #64211c;
  }
  .motto {
    text-align: center;
    font-size: 14px;
    letter-spacing: .05em;
    color: #806a5d;
    padding-bottom: 26px;
    border-bottom: 1px solid var(--line);
  }
  .chapters { display: grid; gap: clamp(5px,1.8vh,22px); margin-top: 3vh; }
  .chapter {
    padding-left: 10%;
    height: clamp(43px,6.3vh,58px);
    font-size: 17px;
    letter-spacing: .09em;
    gap: 18px;
    border-radius: 0 5px 5px 0;
    &.current { color: #87251d; background: #f5e5df; box-shadow: inset 3px 0 var(--accent); font-weight: bold; }
  }
  .ordinal { font: 14px Arial,sans-serif; color: var(--accent); }
  .screen, .canvas { position: relative; flex: 1; min-width: 0; min-height: 0; }
  .screen { display: flex; flex-direction: column; }
  .canvas { container-type: size; }
  .frame {
    position: absolute;
    left: 50%;
    top: 50%;
    width: min(100cqw, calc(100cqh * 16 / 9));
    height: min(100cqh, calc(100cqw * 9 / 16));
    transform: translate(-50%, -50%);
  }
  .picture, .movie { position: absolute; inset: 0; width: 100%; height: 100%; }
  .picture { pointer-events: none; object-fit: fill; opacity: 0; transition: opacity .24s; }
  .shown { opacity: 1; }
  .movie { background: #f8f5ef; }
  .play, .return {
    position: absolute;
    color: white;
    background: var(--accent);
    border-radius: 24px;
    padding: 0 22px;
    height: 44px;
    &:hover { background: #842019; color: white; }
    &:active { background: #691911; }
  }
  .play {
    top: 50%;
    left: 50%;
    width: 48px;
    height: 48px;
    padding: 0;
    border-radius: 50%;
    justify-content: center;
    transform: translate(-50%, -50%);
  }
  .return { top: 14px; left: 14px; }
  .controls {
    display: grid;
    grid-template-columns: 1fr auto 1fr;
    align-items: center;
    height: 54px;
    position: relative;
    padding: 0 14px;
    background: #fffcf7;
    transition: opacity .2s;
  }
  .track { position: absolute; top: 0; width: 100%; background: var(--line); }
  .progress { height: 2px; background: var(--accent); transition: width .24s; }
  .pagination { display: flex; align-items: center; gap: 14px; }
  .counter { font: 16px Arial,sans-serif; font-variant-numeric: tabular-nums; }
  .counter text, .counter uni-text { color: #8c8075; padding: 0 6px; }
  .expand { justify-self: end; }
  &.presenting .controls {
    position: absolute;
    bottom: 0;
    left: 0;
    right: 0;
    background: rgba(255,252,247,.91);
    &.hidden { opacity: 0; visibility: hidden; pointer-events: none; }
  }
}
</style>
<style>
.dec-player .frame .launch-road{position:absolute;bottom:13%;left:12%;height:auto;padding:.65em 2em;border-radius:3em;background:linear-gradient(#cd391e,#941809);font:bold clamp(18px,2vw,35px) serif;color:#fff5da;border:2px solid #ecbd62;box-shadow:0 5px 14px #652a1640}
.dec-player .canvas .launch-road:hover{filter:brightness(1.12)}
</style>
