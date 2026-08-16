const { chromium } = require('/opt/data/quickkitai_mvp/node_modules/playwright');
(async () => {
  try {
    const browser = await chromium.connectOverCDP('http://127.0.0.1:9222');
    console.log('CONNECTED_OK');
    const contexts = browser.contexts;
    console.log('contexts', contexts.length);
    for (const ctx of contexts) {
      console.log('  ctx pages', ctx.pages().length);
      for (const pg of ctx.pages()) console.log('    page url', pg.url());
    }
    await browser.close();
    console.log('CLOSED_OK');
  } catch (e) {
    console.log('ERR', e.message);
  }
})();
