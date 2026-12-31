// A title travels: the words you click in a list become the heading of the page they lead to, and go back again.
// The page you leave writes down in sessionStorage that its title sets off, so that the next one knows it is coming.
// A browser without transitions between pages opens the page as always. The ink of the titles is in shared.css.
(function () {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return

  const heading = () => document.querySelector('.post-header h1')
  const listed = path => {
    const link = [...document.querySelectorAll('.post-item h2 a, .featured h3 a')].find(a => a.pathname === path)
    return link && link.parentNode
  }
  const inSight = title => {
    const { top, bottom } = title.getBoundingClientRect()
    return bottom > 0 && top < innerHeight
  }

  function name(title, transition) {
    title.classList.add('travels')
    transition.finished.finally(() => title.classList.remove('travels'))
  }

  function from(path) {  // read once, or changed when a path is given
    try {
      const before = sessionStorage.getItem('title-from')
      path ? sessionStorage.setItem('title-from', path) : sessionStorage.removeItem('title-from')
      return before
    } catch { return null }  // storage is closed to us: the page opens without a travelling title
  }

  addEventListener('pageswap', event => {
    from(null)
    if (!event.viewTransition || !event.activation || !event.activation.entry.url) return
    const there = new URL(event.activation.entry.url).pathname
    const upwards = location.pathname !== there && location.pathname.startsWith(there)
    const title = listed(there) || (upwards && heading())
    if (!title || !inSight(title)) return
    name(title, event.viewTransition)
    from(location.pathname)
  })

  addEventListener('pagereveal', event => {
    document.querySelectorAll('.travels').forEach(old => old.classList.remove('travels'))  // this page was kept while we were away
    const before = from(null)
    if (!event.viewTransition || !before) return
    const title = listed(before) || (location.pathname.startsWith(before) && heading())
    if (!title || !inSight(title)) return
    name(title, event.viewTransition)
    if (title === heading()) document.documentElement.classList.add('arrived')  // its ink is dry
  })
})()
