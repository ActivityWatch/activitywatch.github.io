const assert = require('node:assert/strict');
const { test } = require('node:test');
const { createAdapter } = require('../go/download-adapter.cjs');

function fixture(overrides = {}) {
  const events = [];
  const link = new EventTarget();
  link.href = '/go/?src=download';
  const options = {
    enabled: true, eligible: true, analyticsReady: true, link,
    crypto: { getRandomValues(words) { words[0] = 0xffffffff; return words; } },
    submit: (kind, assignment) => events.push({ kind, ...assignment }),
    ...overrides,
  };
  return { link, events, adapter: createAdapter(options) };
}

test('disabled adapter never consults collaborators or mutates a link', () => {
  const f = fixture({ enabled: false, crypto: { getRandomValues() { throw Error('called'); } } });
  assert.equal(f.adapter.start(), null);
  f.link.dispatchEvent(new Event('click', { cancelable: true }));
  assert.equal(f.link.href, '/go/?src=download');
  assert.deepEqual(f.events, []);
});

test('assignment precedes first click; init/click and teardown are idempotent', () => {
  const f = fixture();
  const assigned = f.adapter.start();
  assert.equal(f.adapter.start(), assigned);
  assert.equal(f.link.href, '/go/?src=download-exp001-b');
  const event = new Event('click', { cancelable: true });
  f.link.dispatchEvent(event);
  f.link.dispatchEvent(new Event('click'));
  assert.equal(event.defaultPrevented, false);
  assert.deepEqual(f.events.map(e => e.kind), ['assignment', 'click']);
  f.adapter.stop();
  f.adapter.stop();
  f.link.dispatchEvent(new Event('click'));
  assert.equal(f.events.length, 2);
  assert.equal(f.link.href, '/go/?src=download');
  assert.equal(f.adapter.start(), null);
});

for (const missing of [
  { eligible: false }, { analyticsReady: false }, { link: null },
  { crypto: null }, { submit: null },
  { crypto: { getRandomValues() { throw Error('unavailable'); } } },
]) {
  test(`missing prerequisite ${Object.keys(missing)[0]} leaves the original link`, () => {
    const f = fixture(missing);
    assert.equal(f.adapter.start(), null);
    assert.equal(f.adapter.start(), null);
    f.link.dispatchEvent(new Event('click'));
    assert.deepEqual(f.events, []);
    assert.equal(f.link.href, '/go/?src=download');
  });
}

test('throwing analytics does not break navigation and is not reported delivered', () => {
  const f = fixture({ submit() { throw Error('blocked'); } });
  assert.ok(f.adapter.start());
  const event = new Event('click', { cancelable: true });
  f.link.dispatchEvent(event);
  assert.equal(event.defaultPrevented, false);
  assert.equal(f.adapter.delivery(), 'unknown');
});

test('callbacks that dispatch clicks synchronously cannot put click before assignment', () => {
  const link = new EventTarget();
  link.href = '/original';
  const order = [];
  const f = fixture({ link, submit(kind) { order.push(kind); link.dispatchEvent(new Event('click')); } });
  f.adapter.start();
  assert.deepEqual(order, ['assignment']);
  link.dispatchEvent(new Event('click'));
  assert.deepEqual(order, ['assignment', 'click']);
});

for (const stage of ['randomness', 'assignment']) {
  test(`stop during ${stage} cannot resume initialization`, () => {
    let adapter;
    const link = new EventTarget();
    link.href = '/original';
    const events = [];
    adapter = createAdapter({
      enabled: true, eligible: true, analyticsReady: true, link,
      crypto: { getRandomValues(words) {
        if (stage === 'randomness') adapter.stop();
        words[0] = 0;
        return words;
      } },
      submit(kind) { events.push(kind); if (stage === 'assignment') adapter.stop(); },
    });
    assert.equal(adapter.start(), null);
    link.dispatchEvent(new Event('click'));
    adapter.stop();
    assert.equal(link.href, '/original');
    assert.deepEqual(events, stage === 'randomness' ? [] : ['assignment']);
    assert.equal(adapter.start(), null);
  });
}
