// Manual offline real-DOM replay, not part of the Node-only CI entry.
// PLAYWRIGHT_MODULE=/absolute/path/to/playwright CHROMIUM_EXECUTABLE=/path/to/chrome \
//   node scripts/test_download_adapter_browser.cjs
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const root = path.join(__dirname, '..');

(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM_EXECUTABLE || undefined,
    headless: true,
  });
  try {
    const page = await browser.newPage();
    const requests = [];
    await page.route('**/*', route => { requests.push(route.request().url()); route.abort(); });
    // A real base URL exposes href-property normalization without loading a site.
    await page.setContent('<base href="https://activitywatch.net/downloads/">' +
      '<a id="support" href="/go/?src=download">Support</a>');
    await page.addScriptTag({ content: '(function(){const module={exports:{}};\n' +
      fs.readFileSync(path.join(root, 'go/download-assignment.cjs'), 'utf8') +
      '\nwindow.assignmentModule=module.exports;})();' });
    await page.addScriptTag({ content: '(function(){const module={exports:{}}; const require=()=>window.assignmentModule;\n' +
      fs.readFileSync(path.join(root, 'go/download-adapter.cjs'), 'utf8') +
      '\nwindow.adapterModule=module.exports;})();' });
    // Observe every activation before the fixture cancels real navigation.
    // Preserve each sample: a later post-stop click must not overwrite it.
    await page.evaluate(() => {
      window.activations = [];
      for (const type of ['click', 'auxclick']) {
        document.addEventListener(type, event => {
          window.activations.push({ type, button: event.button, prevented: event.defaultPrevented });
          event.preventDefault();
        });
      }
    });
    for (const activation of ['keyboard', 'middle']) {
      const report = await page.evaluate(() => {
        const link = document.querySelector('#support');
        const events = [];
        window.activations = [];
        const adapter = window.adapterModule.createAdapter({
          enabled: true, eligible: true, analyticsReady: true, link,
          crypto: { getRandomValues(words) { words[0] = 0; return words; } },
          submit: (kind, value) => events.push({ kind, ...value }),
        });
        adapter.start();
        adapter.start();
        window.fixture = { adapter, events, link };
        return { kinds: events.map(e => e.kind), href: link.getAttribute('href') };
      });
      assert.deepEqual(report.kinds, ['assignment']);
      assert.equal(report.href, '/go/?src=download-exp001-a');
      if (activation === 'keyboard') {
        await page.locator('#support').focus();
        await page.keyboard.press('Enter');
      } else {
        await page.locator('#support').click({ button: 'right' });
        assert.deepEqual(await page.evaluate(() => window.fixture.events.map(e => e.kind)), ['assignment']);
        await page.locator('#support').click({ button: 'middle' });
      }
      assert.deepEqual(await page.evaluate(() => window.fixture.events.map(e => e.kind)), ['assignment', 'click']);
      await page.locator('#support').click();
      const beforeStop = await page.evaluate(() => ({
        kinds: window.fixture.events.map(e => e.kind), activations: window.activations.slice(),
      }));
      assert.deepEqual(beforeStop.kinds, ['assignment', 'click']);
      assert.ok(beforeStop.activations.some(e => activation === 'middle' ? e.type === 'auxclick' && e.button === 1 : e.type === 'click'));
      assert.ok(beforeStop.activations.length >= 2);
      assert.ok(beforeStop.activations.every(e => e.prevented === false));
      const after = await page.evaluate(() => {
        window.fixture.adapter.stop();
        window.fixture.link.click();
        window.fixture.link.dispatchEvent(new MouseEvent('auxclick', { button: 1, bubbles: true, cancelable: true }));
        return { afterStop: window.fixture.events.length, href: window.fixture.link.getAttribute('href') };
      });
      assert.equal(after.afterStop, 2);
      assert.equal(after.href, '/go/?src=download');
    }
    assert.deepEqual(requests, []);
    console.log(JSON.stringify({ pass: true, assignmentBeforeClick: true,
      keyboardThenPointerDedup: true, middleThenPointerDedup: true,
      navigationNotPrevented: true, cleanup: true, networkRequests: 0 }, null, 2));
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
