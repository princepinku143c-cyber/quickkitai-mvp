const { chromium } = require('playwright');
const SOCIAL = '/opt/data/quickkitai_mvp/social';

(async () => {
  const browser = await chromium.connectOverCDP('http://127.0.0.1:9222');
  const contexts = browser.contexts();
  const context = contexts.length ? contexts[0] : await browser.newContext();
  const pages = context.pages();
  const page = pages.length ? pages[0] : await context.newPage();
  page.setDefaultTimeout(20000);

  try {
    console.log('Navigating to https://www.instagram.com/ ...');
    const resp = await page.goto('https://www.instagram.com/', { waitUntil: 'domcontentloaded', timeout: 60000 });
    console.log('HTTP status:', resp ? resp.status() : 'none');
    await page.waitForTimeout(8000);
    await page.screenshot({ path: SOCIAL + '/ig_recon_home.png' });
    console.log('URL after load:', page.url());
    // Check login: look for username in top bar or "Log in" button
    const loginBtn = await page.getByRole('button', { name: /log in/i }).first().isVisible({timeout: 3000}).catch(()=>false);
    const profileLink = await page.locator('a[href*="/' + '' + '"]').count();
    console.log('Login button visible?', loginBtn);
  } catch (e) {
    console.error('ERR:', e.message);
    await page.screenshot({ path: SOCIAL + '/ig_recon_err.png' }).catch(()=>{});
  } finally {
    await browser.close().catch(()=>{});
  }
})();
