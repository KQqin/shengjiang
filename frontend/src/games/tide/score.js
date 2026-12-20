// 音轨只由剧情环节决定，轮次本身不触发换曲。
const eventPhases = new Set(['story', 'countdown', 'vote', 'report'])
const resultPhases = new Set(['ending', 'finish', 'ranking'])
const celebrationPhases = new Set(['award', 'review', 'closing'])

export function cueFor({round, phase, ending}) {
  if (eventPhases.has(phase)) return round === 2 ? 'port' : 'rush'
  if (resultPhases.has(phase)) {
    return ending === 'full' ? 'sail' : ending === 'low' ? 'wait' : 'dispatch'
  }
  if (celebrationPhases.has(phase)) return 'sail'
  return 'dispatch'
}

// 同一环节只调整音量，不重置播放进度。循环交给浏览器原生播放器。
export function loopCue(player, cue) {
  const src = '/static/tide/' + cue + '.wav'
  player.loop = true
  if (player.getAttribute('src') !== src) {
    player.volume = 0
    player.src = src
  }
}
