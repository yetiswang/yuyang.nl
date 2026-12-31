// Counts visits without cookies, through GoatCounter (https://www.goatcounter.com).
//
// Sent: the page, its title, the name of the site or app a visitor came from, the marks of a campaign in the address
// (utm_source and the like) and the width of the screen; for a clicked link to another site, its address and its words.
// GoatCounter makes the browser, the system and the country (in the US, Russia and China the region too) out of what every
// request carries, and keeps no IP address.
// Kept in the browser: the choice of ?count=off, and from the home page to the river a note of where a visitor came from.
// To leave your own visits out, open a page once with ?count=off in each browser you use; ?count=on undoes it.
// Counted on yuyang.nl only, not in a frame, and not in a browser steered by a program, such as the checks in scripts/.
// No ?. and no ?? here: see time-travel/way-out.js.
(() => {
  const COUNTER = 'https://yuyang-nl.goatcounter.com/count'
  const root = document.documentElement
  if (root.classList.contains('away')) return // the home page, on the way to the river: that page counts
  if (!window.URLSearchParams || !window.fetch) return

  // The home page sends a new visitor on to the river, and leaves here where they came from and with what address.
  let from = document.referrer, address = location.search
  try {
    const came = sessionStorage.getItem('came')
    sessionStorage.removeItem('came')
    if (came) [from, address] = came.split(' ')
  } catch (refused) {}

  const choice = new URLSearchParams(address).get('count')
  let off = choice === 'off'
  try {
    if (off) localStorage.setItem('visits-off', '1')
    if (choice === 'on') localStorage.removeItem('visits-off')
    off = !!localStorage.getItem('visits-off')
  } catch (refused) {}
  if (off || location.host !== 'yuyang.nl' || navigator.webdriver || window.parent !== window) return

  function send(fields) {
    const query = new URLSearchParams({ s: screen.width, rnd: Math.random().toString(36).slice(2, 8) })
    Object.keys(fields).forEach(name => { if (fields[name]) query.set(name, fields[name].slice(0, 300)) })
    // where the counter cannot be reached, the visitor notices nothing
    fetch(COUNTER + '?' + query, { mode: 'no-cors', credentials: 'omit', keepalive: true }).catch(() => {})
  }

  function page() {
    let site = ''
    try {
      const before = new URL(from)
      if (before.host !== location.host) site = before.protocol + '//' + before.host + '/' // origin says null for an app
    } catch (none) {}
    const marks = new URLSearchParams()
    new URLSearchParams(address).forEach((value, name) => { if (name.indexOf('utm_') === 0) marks.set(name, value) })
    send({ p: location.pathname.replace(/index\.html$/, ''), t: document.title, r: site, q: String(marks) && '?' + marks })
  }

  // a page opened in the background counts when it is first looked at
  if (document.visibilityState === 'visible') page()
  else document.addEventListener('visibilitychange', page, { once: true })

  function clicked(event) {
    const link = event.target.closest && event.target.closest('a[href]')
    if (!link || event.button > 1 || !/^https?:$/.test(link.protocol) || link.host === location.host) return
    send({ p: 'out/' + link.host + link.pathname.replace(/\/$/, ''), t: link.textContent.trim(), e: 'true' })
  }
  addEventListener('click', clicked, true)
  addEventListener('auxclick', clicked, true)
})()
