// Disabled, side-effect-free prototype for the download Support-link experiment.
// Not imported by any page. A reviewed browser adapter must supply crypto uint32
// randomness and proven eligibility/analytics readiness. No storage or identifiers.
// One instance per document; skipped or failed initialization never rerolls.
function createAssignment({ enabled = false } = {}) {
  let initialized = false;
  let assignment = null;
  let clicked = false;

  return {
    assign(context = {}) {
      if (initialized) return assignment;
      initialized = true;
      if (enabled !== true || !context || context.eligible !== true ||
          context.analyticsReady !== true || typeof context.randomWord !== 'function') {
        return null;
      }
      let word;
      try {
        word = context.randomWord();
      } catch {
        return null;
      }
      if (!Number.isInteger(word) || word < 0 || word > 0xffffffff) return null;
      const arm = word < 0x80000000 ? 'a' : 'b';
      assignment = Object.freeze({
        experiment: 'aw-download-support-001', version: 1, arm,
        source: 'download-exp001-' + arm,
      });
      return assignment;
    },
    firstClick() {
      if (!assignment || clicked) return null;
      clicked = true;
      return assignment;
    },
  };
}

module.exports = { createAssignment };
