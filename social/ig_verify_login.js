const { chromium } = require('playwright');
const SOCIAL = '/opt/data/quickkitai_mvp/social';

(async () => {
  const browser = await chromium.connectOverCDP('http://127.0.0.1:9222');
  const ctx = browser.contexts().length ? browser.contexts()[0] : await browser.newContext();
  const page = ctx.pages().length ? ctx.pages()[0] : await ctx.newPage();
  page.setDefaultTimeout(20000);
  try {
    if (!page.url().includes('instagram.com')) {
      await page.goto('https://www.instagram.com/', { waitUntil: 'domcontentloaded', timeout: 60000 });
    }
    await page.waitForTimeout(5000);
    const cookies = await ctx.cookies('https://www.instagram.com');
    const names = cookies.map(c => c.name);
    const hasSession = names.includes('sessionid');
    const loginBtn = await page.getByRole('button', { name: /log in/i }).first().isVisible({timeout: 3000}).catch(()=>false);
    await page.screenshot({ path: SOCIAL + '/ig_login_blocked.png' });
    console.log('DEFINITIVE_LOGIN_CHECK:');
    console.log('  instagram cookies present:', JSON.stringify(names));
    console.log('  has sessionid?', hasSession);
    console.log('  login button visible?', loginBtn);
    console.log('  => LOGGED_IN:', hasSession);
    console.log('  evidence screenshot: ig_login_blocked.png');
  } catch (e) {
    console.error('ERR', e.message);
  } finally {
    await browser.close().catch(()=>{});
  }
})();
