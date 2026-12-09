// Offline only: the assignment module is not loaded by any public page.
const assert = require('node:assert/strict');
const { test } = require('node:test');
const { createAssignment } = require('../go/download-assignment.cjs');

function eligible(randomWord = () => 0) {
  return { eligible: true, analyticsReady: true, randomWord };
}

test('disabled by default without consulting randomness', () => {
  let draws = 0;
  const assignment = createAssignment();
  assert.equal(assignment.assign(eligible(() => { draws++; return 0; })), null);
  assert.equal(draws, 0);
  assert.equal(assignment.firstClick(), null);
});

test('enabled deterministic boundary maps the uint32 space to equal finite arms', () => {
  for (const [word, arm, source] of [
    [0, 'a', 'download-exp001-a'],
    [0x7fffffff, 'a', 'download-exp001-a'],
    [0x80000000, 'b', 'download-exp001-b'],
    [0xffffffff, 'b', 'download-exp001-b'],
  ]) {
    const result = createAssignment({ enabled: true }).assign(eligible(() => word));
    assert.deepEqual(result, {
      experiment: 'aw-download-support-001', version: 1, arm, source,
    });
    assert.equal(Object.isFrozen(result), true);
  }
});

test('same document object draws once and records at most one first click', () => {
  let draws = 0;
  const assignment = createAssignment({ enabled: true });
  const first = assignment.assign(eligible(() => { draws++; return 0; }));
  assert.equal(assignment.assign(eligible(() => 0xffffffff)), first);
  assert.equal(draws, 1);
  assert.equal(assignment.firstClick(), first);
  assert.equal(assignment.firstClick(), null);
  assert.equal(assignment.assign(eligible()), first);
});

test('a new document object does not preserve the old document arm or click', () => {
  const first = createAssignment({ enabled: true });
  const second = createAssignment({ enabled: true });
  assert.equal(first.assign(eligible()).arm, 'a');
  assert.equal(second.assign(eligible(() => 0xffffffff)).arm, 'b');
  assert.ok(first.firstClick());
  assert.ok(second.firstClick());
});

test('missing eligibility, analytics or randomness never assigns or redraws later', () => {
  for (const context of [
    undefined, null, {}, { eligible: true },
    { ...eligible(), eligible: false },
    { ...eligible(), analyticsReady: false },
    { ...eligible(), randomWord: undefined },
    { ...eligible(), eligible: 'yes' },
  ]) {
    const assignment = createAssignment({ enabled: true });
    assert.equal(assignment.assign(context), null);
    assert.equal(assignment.assign(eligible()), null);
    assert.equal(assignment.firstClick(), null);
  }
});

for (const word of [NaN, Infinity, -1, 0x100000000, 0.5, '0', null, undefined]) {
  test(`invalid random word ${String(word)} cannot assign`, () => {
    const assignment = createAssignment({ enabled: true });
    assert.equal(assignment.assign(eligible(() => word)), null);
    assert.equal(assignment.assign(eligible()), null);
    assert.equal(assignment.firstClick(), null);
  });
}

test('failed randomness is terminal for this document, not a reroll', () => {
  const assignment = createAssignment({ enabled: true });
  assert.equal(assignment.assign(eligible(() => { throw new Error('unavailable'); })), null);
  assert.equal(assignment.assign(eligible()), null);
});

test('a click before assignment neither creates nor consumes an assignment', () => {
  const assignment = createAssignment({ enabled: true });
  assert.equal(assignment.firstClick(), null);
  const result = assignment.assign(eligible());
  assert.equal(assignment.firstClick(), result);
});

test('only literal enabled=true opts in; arbitrary arm/source options have no effect', () => {
  assert.equal(createAssignment({ enabled: 'true' }).assign(eligible()), null);
  assert.equal(createAssignment({ enabled: 1 }).assign(eligible()), null);
  const result = createAssignment({ enabled: true, arm: 'c', source: 'evil' }).assign(eligible());
  assert.equal(result.arm, 'a');
  assert.equal(result.source, 'download-exp001-a');
});
