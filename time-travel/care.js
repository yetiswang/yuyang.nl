// What both scenes do when something does not come, comes late, or the visitor looks away.
const note = document.createElement('p')
note.id = 'told'
note.setAttribute('role', 'status')
document.body.append(note)
let fading = 0

// a slip of paper over the scene; it goes by itself
export function tell(words, stay = 9000) {
  note.textContent = words
  note.classList.add('on')
  clearTimeout(fading)
  fading = setTimeout(() => note.classList.remove('on'), stay)
}

// true when the work is done in time, false when it fails or takes too long
export const inTime = (work, ms = 30000) => Promise.race([
  work.then(() => true, () => false),
  new Promise(done => setTimeout(() => done(false), ms)),
])

// the raft waits for the night; after a moment the slip says that something is still coming
export async function patiently(coming) {
  const late = setTimeout(() => tell('One moment', 60000), 600)
  const here = await coming
  clearTimeout(late)
  note.classList.remove('on')
  return here
}

// The hour turns when its pictures are here, and the button says so then, not before.
// The last choice wins. A choice whose pictures do not come is undone.
export function hours({load, turn, undo, name, label}) {
  let latest = 0
  return async (hour, chosen = false) => {
    const mine = ++latest
    const waiting = chosen && setTimeout(() => { if (mine === latest) label.textContent = 'One moment' }, 500)
    const here = await inTime(load(hour))
    clearTimeout(waiting)
    if (mine !== latest) return
    if (here) return turn(hour)
    undo()
    if (chosen) tell(`${name(hour)} did not load. Check your connection and try again.`)
  }
}

// no river behind an article that opened in another tab
export function restWhenHidden(sound) {
  let resting = false
  document.addEventListener('visibilitychange', () => {
    const player = sound()
    if (!player) return
    if (document.hidden && player.state === 'running') {
      resting = true
      player.suspend()
    } else if (!document.hidden && resting) {
      resting = false
      player.resume()
    }
  })
}
