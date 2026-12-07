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
    await page.setContent('<a id="support" href="/go/?src=download">Support</a>');
    await page.addScriptTag({ content: '(function(){const module={exports:{}};\n' +
      fs.readFileSync(path.join(root, 'go/download-assignment.cjs'), 'utf8') +
      '\nwindow.assignmentModule=module.exports;})();' });
    await page.addScriptTag({ content: '(function(){const module={exports:{}}; const require=()=>window.assignmentModule;\n' +
      fs.readFileSync(path.join(root, 'go/download-adapter.cjs'), 'utf8') +
      '\nwindow.adapterModule=module.exports;})();' });
    const report = await page.evaluate(() => {
      const link = document.querySelector('#support');
      const events = [];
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
    // Record whether the adapter prevented activation before this fixture
    // cancels the real navigation. No network request or purchase is allowed.
    await page.evaluate(() => document.addEventListener('click', event => {
      window.adapterPreventedNavigation = event.defaultPrevented;
      event.preventDefault();
    }));
    await page.locator('#support').focus();
    await page.keyboard.press('Enter');
    await page.locator('#support').click();
    const after = await page.evaluate(() => {
      const kinds = window.fixture.events.map(e => e.kind);
      window.fixture.adapter.stop();
      window.fixture.link.click();
      return {
        kinds, afterStop: window.fixture.events.length,
        href: window.fixture.link.getAttribute('href'),
        prevented: window.adapterPreventedNavigation,
      };
    });
    assert.deepEqual(after.kinds, ['assignment', 'click']);
    assert.equal(after.afterStop, 2);
    assert.equal(after.href, '/go/?src=download');
    assert.equal(after.prevented, false);
    assert.deepEqual(requests, []);
    console.log(JSON.stringify({ pass: true, assignmentBeforeClick: true,
      keyboardThenPointerDedup: true, cleanup: true, networkRequests: 0 }, null, 2));
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
