// The piece that goes with watching the water. Its file is asked for at the first look, it plays once,
// and it goes softly when the visitor turns away. `output` gives the node behind the sound button.
export function piece(file, output, credit) {
  let player = null
  let level = null
  let watching = false
  let stopping = 0
  const play = () => player.play().catch(() => {}) // without music the view is still there
  const fade = (to, seconds) => level.gain.setTargetAtTime(to, level.context.currentTime, seconds / 3)
  // the player is named for as long as the piece goes on
  const name = () => credit.classList.toggle('on', watching && !player.paused && !player.ended && player.readyState > 2)

  function start() {
    const out = output()
    if (!out) return
    clearTimeout(stopping)
    const look = !watching
    watching = true
    if (!player || player.error) {
      player = new Audio(file)
      player.onplaying = player.onpause = player.onended = name
      level = out.context.createGain()
      level.gain.value = 0
      out.context.createMediaElementSource(player).connect(level).connect(out)
    }
    fade(1, 1)
    if (look || !player.ended) play() // after the end only a new look begins again
    name()
  }

  function stop() {
    watching = false
    if (!player) return
    name()
    fade(0, 1.5)
    clearTimeout(stopping)
    stopping = setTimeout(() => {
      player.pause()
      player.currentTime = 0
    }, 2200)
  }

  document.addEventListener('visibilitychange', () => {
    if (!watching || !player || player.ended) return
    if (document.hidden) player.pause()
    else play()
  })
  return {start, stop, level: () => level ? level.gain.value : 0}
}
