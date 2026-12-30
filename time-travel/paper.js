// The way to and from the plain site: a sheet of its paper lifts off the scene when a visitor comes in from there,
// and settles over the scene when they go back. The sheet itself is in cross.css.
// A plain script in the head, so the sheet is there from the first frame. No ?. and no ?? here: see way-out.js.
(() => {
  const DOWN = 450, PATIENCE = 8000 // ms until the sheet lies flat, and until it lifts again when no page follows
  const root = document.documentElement, still = matchMedia('(prefers-reduced-motion: reduce)').matches
  const lift = () => root.classList.remove('from-plain', 'to-plain')
  let leave = 0, giveUp = 0

  const say = leaving => dispatchEvent(new CustomEvent('paper', { detail: leaving })) // the sound goes down too

  function color() {
    let theme = 'light' // like the plain pages when nothing can be read
    try { theme = localStorage.getItem('theme') } catch (refused) {}
    if (theme !== 'dark' && theme !== 'light') theme = matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
    root.classList.toggle('dark-paper', theme === 'dark')
  }

  // The first visit comes by way of the home page too, but nobody saw that one: index.html leaves a note.
  function cameFromPlain() {
    let straight = true
    try {
      straight = sessionStorage.getItem('straight')
      sessionStorage.removeItem('straight')
    } catch (refused) {}
    const how = performance.getEntriesByType('navigation')[0]
    return !straight && !(how && how.type !== 'navigate') &&
      document.referrer.indexOf(location.origin + '/') === 0 && document.referrer.indexOf('/time-travel/') < 0
  }

  if (cameFromPlain() && !still) {
    color()
    root.classList.add('from-plain')
    addEventListener('animationend', event => { if (event.target === root) root.classList.remove('from-plain') })
  }

  // Leaving from the loading screen leaves no trace of the scene: Back leads to where the visitor came from.
  // No click gets through to the scene, so no sound starts either.
  addEventListener('click', event => {
    const link = event.target.closest('a[href="/#plain"]')
    if (!link) return
    event.stopPropagation()
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return // a new tab or window
    event.preventDefault()
    if (root.classList.contains('to-plain')) return
    const go = () => link.closest('#intro') ? location.replace(link.href) : location.assign(link.href)
    if (still) return go()
    color()
    root.classList.remove('from-plain')
    root.classList.add('to-plain')
    say(true)
    leave = setTimeout(go, DOWN)
    giveUp = setTimeout(() => { lift(); say(false) }, DOWN + PATIENCE)
  }, true)

  addEventListener('pageshow', event => {
    if (!event.persisted) return
    clearTimeout(leave)
    clearTimeout(giveUp)
    lift()
    say(false)
  })
})()
