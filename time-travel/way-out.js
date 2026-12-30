// What a visitor sees when a scene cannot run: what happened, on the loading screen, and a way out.
// A plain script that loads before the scene, so it also works when the scene never starts.
// It must be readable for browsers too old for the scene: no ?. and no ?? here.
(() => {
  const WORDS = {
    graphics: 'This scene needs 3D graphics and a recent browser. Everything on the site is also on the plain pages.',
    network: 'Part of the scene did not arrive.',
    lost: 'The scene was closed to free memory.',
  }
  const PATIENCE = 20, PATIENCE_AFTER_ERROR = 3 // seconds without progress on the bar
  const find = selector => document.querySelector(selector)
  let shown = '', leaving = false, erred = false, locked = []

  function say(reason) {
    if (shown || leaving) return
    shown = reason
    const screen = find('#intro'), out = document.createElement('div'), sound = find('#snd')
    if (reason === 'lost' && sound.getAttribute('aria-pressed') === 'true') sound.click()
    out.id = 'out'
    out.tabIndex = -1
    out.setAttribute('role', 'alert')
    out.innerHTML = `<p>${WORDS[reason]}</p>${reason === 'graphics' ? '' : '<button>Try again</button>'}<a href="/#plain">Plain site</a>`
    if (reason !== 'graphics') out.querySelector('button').addEventListener('click', () => location.reload())
    locked = Array.from(document.body.children).filter(other => other !== screen && !other.inert)
    locked.forEach(other => { other.inert = true })
    screen.classList.add('out')
    screen.append(out)
    out.focus()
  }

  // the file came after all
  function takeBack() {
    if (shown !== 'network') return
    shown = ''
    find('#out').remove()
    find('#intro').classList.remove('out')
    locked.forEach(other => { other.inert = false })
  }

  function canRun() {
    try {
      new DecompressionStream('deflate-raw')
      return !!document.createElement('canvas').getContext('webgl2')
    } catch (missing) {
      return false
    }
  }

  // An error alone proves nothing: browser extensions and in-app browsers fail in this window too.
  // It counts when the bar then stands still.
  function failed(event) {
    if (event.target !== window && event.target.tagName !== 'SCRIPT') return // a style sheet or a picture
    erred = true
    if (!find('#intro').classList.contains('off') && !canRun()) say('graphics')
  }

  let before = '', still = 0
  const watch = setInterval(() => {
    const now = find('#bar i').style.transform
    if (find('#intro').classList.contains('off')) {
      clearInterval(watch)
      takeBack()
    } else if (now !== before) {
      before = now
      still = 0
      takeBack()
    } else if (!document.hidden && ++still >= (erred ? PATIENCE_AFTER_ERROR : PATIENCE)) {
      say('network')
    }
  }, 1000)

  addEventListener('error', failed, true)
  addEventListener('unhandledrejection', failed)
  addEventListener('webglcontextlost', () => say('lost'), true)
  addEventListener('pagehide', () => { leaving = true })
  addEventListener('pageshow', () => { leaving = false })
})()
