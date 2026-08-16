// Ready-to-run QuickKit AI Reel uploader (Instagram, VPS Chrome CDP :9222)
// Pre-req: Chrome running with CDP on 9222 AND logged into instagram.com as @quickkitai.
// This script STOPS at the final "Share" publish button (does NOT click it) per task rules.
// Run: NODE_PATH=/opt/data/profiles/swarm/home/.npm-global/lib/node_modules node ig_reel_upload_ready.js

const { chromium } = require('playwright');
const SOCIAL = '/opt/data/quickkitai_mvp/social';
const VIDEO = SOCIAL + '/qk_pika_audio_agent.mp4';
const OUT = SOCIAL + '/ig_upload_result.png';

const CAPTION = `Replies that never sleep. Follow-ups that never forget. 🚀

That's what AI agents do for businesses in 2026 — while most owners still copy-paste the same answers and lose leads to slow response times.

QuickKit AI builds your very own AI agent that:
✅ Handles customer queries on WhatsApp, Telegram & Instagram 24/7
✅ Qualifies leads instantly and books calls automatically
✅ Replies in seconds — not hours — so no enquiry ever goes cold

Real estate agents, SMEs, coaches, founders — imagine a digital employee who never takes a leave, never gets tired, and never forgets a follow-up. That's QuickKit AI. ⚡

No coding. No big team. Just connect your business and watch conversions climb.

👉 Try it free → quickkitai.com
💬 Drop 'AI' in the comments — we'll DM you a live demo!

Follow @quickkitai for more AI business tips. 🔔`;

const HASHTAGS = `#ai #artificialintelligence #aiautomation #aitools #automation
#businessgrowth #digitalmarketing #technology #entrepreneur #startup
#realestate #realestatetech #smallbusinessowner #smebusiness
#entrepreneurmindset #startupindia #businessgrowthindia #aiagentsforbusiness
#aiagents #agenticai #futureofwork #reelitfeelit #nextgenmarketing`;

const FULL = CAPTION + '\n\n' + HASHTAGS;

const sleep = ms => new Promise(r => setTimeout(r, ms));

async function navRetry(page, url, tries = 4) {
  for (let i = 1; i <= tries; i++) {
    try {
      const resp = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
      if (resp && resp.status() === 429) { console.log(`[retry ${i}] 429, waiting 15s`); await sleep(15000); continue; }
      return resp;
    } catch (e) { console.log(`[nav err ${i}]`, e.message); await sleep(8000); }
  }
  return null;
}

async function clickByText(page, re, label) {
  const btns = page.getByRole('button');
  const n = await btns.count();
  for (let i = 0; i < n; i++) {
    try {
      const b = btns.nth(i);
      const t = (await b.innerText()).trim();
      if (re.test(t) && await b.isVisible()) { console.log(`clicked "${label}":`, t); await b.click({ timeout: 5000 }); return true; }
    } catch (e) {}
  }
  return false;
}

async function fillCaption(page, text) {
  const sels = [
    'textarea[aria-label*="caption" i]', 'textarea[placeholder*="caption" i]',
    'textarea', 'div[contenteditable="true"][aria-label*="caption" i]', 'div[contenteditable="true"]'
  ];
  for (const s of sels) {
    try {
      const el = page.locator(s).first();
      if (await el.count()) { await el.click({ timeout: 3000 }).catch(()=>{}); await el.fill(text, { timeout: 5000 }); console.log('caption filled via', s); return true; }
    } catch (e) {}
  }
  return false;
}

(async () => {
  const browser = await chromium.connectOverCDP('http://127.0.0.1:9222');
  const ctx = browser.contexts().length ? browser.contexts()[0] : await browser.newContext();
  const page = ctx.pages().length ? ctx.pages()[0] : await ctx.newPage();
  page.setDefaultTimeout(20000);
  try {
    // LOGIN GUARD
    const cookies = await ctx.cookies('https://www.instagram.com');
    const loggedIn = cookies.some(c => c.name === 'sessionid');
    if (!loggedIn) {
      console.log('BLOCKED: Instagram not logged in (no sessionid). Log in via VNC first, then re-run.');
      await page.screenshot({ path: SOCIAL + '/ig_login_blocked.png' });
      process.exit(0);
    }
    console.log('Login OK (sessionid present). Starting Reel upload...');

    await navRetry(page, 'https://www.instagram.com/create/reel/');
    await sleep(10000);
    await page.screenshot({ path: SOCIAL + '/ig_step1.png' });

    const fi = page.locator('input[type=file]').first();
    await fi.waitFor({ state: 'attached', timeout: 15000 });
    await fi.setInputFiles(VIDEO);
    console.log('Video set. Waiting 20s for processing...');
    await sleep(20000);
    await page.screenshot({ path: SOCIAL + '/ig_step2.png' });

    await clickByText(page, /^next$/i, 'Next');
    await sleep(8000);
    await page.screenshot({ path: SOCIAL + '/ig_step3.png' });

    const capField = page.locator('textarea[aria-label*="caption" i], textarea[placeholder*="caption" i], div[contenteditable="true"]').first();
    const capCount = await capField.count();
    let captionSet = false;
    if (capCount) { captionSet = await fillCaption(page, FULL); }
    await sleep(3000);
    await page.screenshot({ path: SOCIAL + '/ig_step4_caption.png' });

    const shareVisible = await page.getByRole('button', { name: /^share$/i }).first().isVisible({ timeout: 3000 }).catch(()=>false);
    await page.screenshot({ path: OUT });
    const summary = { loggedIn: true, captionFieldCount: capCount, captionSet, hashtagsCount: 23, shareButtonVisible: shareVisible, published: false, screenshot: OUT, status: 'READY_TO_PUBLISH_AWAITING_CONFIRMATION' };
    console.log('SUMMARY_JSON:' + JSON.stringify(summary));
    console.log('STOPPED before final Share (publish). Awaiting confirmation.');
  } catch (e) {
    console.error('ERROR:', e.message);
    await page.screenshot({ path: SOCIAL + '/ig_error.png' }).catch(()=>{});
    process.exit(2);
  } finally {
    await browser.close().catch(()=>{});
  }
})();
