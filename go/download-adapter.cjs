// Unloaded prototype: no page imports this module. The eventual page owner must
// create at most one adapter per document after metric/privacy review.
const { createAssignment } = require('./download-assignment.cjs');

function createAdapter({ enabled = false, eligible = false, analyticsReady = false,
  link, crypto, submit } = {}) {
  const state = createAssignment({ enabled });
  let started = false;
  let stopped = false;
  let assignment = null;
  let originalHref;

  function send(kind, value) {
    try { submit(kind, value); } catch { /* Submission is not a delivery receipt. */ }
  }
  function click() {
    const first = state.firstClick();
    if (first) send('click', first);
  }
  function auxclick(event) {
    if (event.button === 1) click();
  }
  return {
    start() {
      if (stopped) return null;
      if (started) return assignment;
      started = true;
      if (enabled !== true || eligible !== true || analyticsReady !== true ||
          !link || typeof link.addEventListener !== 'function' ||
          typeof link.removeEventListener !== 'function' ||
          typeof link.getAttribute !== 'function' || typeof link.setAttribute !== 'function' ||
          typeof link.removeAttribute !== 'function' || typeof link.href !== 'string' ||
          !crypto || typeof crypto.getRandomValues !== 'function' || typeof submit !== 'function') {
        return null;
      }
      assignment = state.assign({ eligible, analyticsReady, randomWord() {
        const words = new Uint32Array(1);
        crypto.getRandomValues(words);
        return words[0];
      } });
      if (!assignment || stopped) return null;
      originalHref = link.getAttribute('href');
      link.href = '/go/?src=' + assignment.source;
      // Submit before listening: synchronous callbacks cannot create a click
      // outcome before the assignment submission. Never prevent navigation.
      send('assignment', assignment);
      if (stopped) return null;
      link.addEventListener('click', click);
      link.addEventListener('auxclick', auxclick);
      return assignment;
    },
    stop() {
      if (stopped) return;
      stopped = true;
      if (originalHref !== undefined) {
        link.removeEventListener('click', click);
        link.removeEventListener('auxclick', auxclick);
        if (originalHref === null) link.removeAttribute('href');
        else link.setAttribute('href', originalHref);
      }
    },
    delivery() { return 'unknown'; },
  };
}

module.exports = { createAdapter };
