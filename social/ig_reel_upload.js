const { chromium } = require('playwright');
const fs = require('fs');

const VIDEO = '/opt/data/quickkitai_mvp/social/qk_pika_audio_agent.mp4';
const SOCIAL = '/opt/data/quickkitai_mvp/social';
const OUT = SOCIAL + '/ig_upload_result.png';

function log(...a){ console.log('[IG]', ...a); }

async function clickButtonByText(page, patterns, label){
  for (const p of patterns){
    try {
      const btn = page.getByRole('button', { name: p, exact: false }).first();
      if (await btn.count() && await btn.isVisible({ timeout: 2000 }).catch(()=>false)){
        log(`Clicking "${label}" (match: ${p})`);
        await btn.click({ timeout: 5000 });
        return true;
      }
    } catch(e){ /* try next */ }
  }
  return false;
}

async function fillCaption(page, text){
  // Try textarea first (modern IG uses textarea aria-label "Write a caption...")
  const candidates = [
    'textarea[aria-label*="caption" i]',
    'textarea[placeholder*="caption" i]',
    'textarea',
    'div[contenteditable="true"][aria-label*="caption" i]',
    'div[contenteditable="true"]',
  ];
  for (const sel of candidates){
    try {
      const el = page.locator(sel).first();
      if (await el.count()){
        await el.click({ timeout: 3000 }).catch(()=>{});
        await el.fill(text, { timeout: 5000 });
        log(`Caption filled via selector: ${sel}`);
        return true;
      }
    } catch(e){ /* try next */ }
  }
  return false;
}

(async () => {
  let browser;
  try {
    browser = await chromium.connectOverCDP('http://127.0.0.1:9222');
    const contexts = browser.contexts();
    const context = contexts.length ? contexts[0] : await browser.newContext();
    const pages = context.pages();
    const page = pages.length ? pages[0] : await context.newPage();
    page.setDefaultTimeout(15000);

    log('Navigating to /create/reel/ ...');
    await page.goto('https://www.instagram.com/create/reel/', { waitUntil: 'load', timeout: 120000 });
    await page.waitForTimeout(10000);
    await page.screenshot({ path: SOCIAL + '/ig_step1.png' });
    log('After-nav screenshot saved: ig_step1.png');

    // Detect login state
    const url1 = page.url();
    log('Current URL:', url1);
    const loggedOut = await page.getByText(/Log in|Sign up/i).first().isVisible({timeout: 3000}).catch(()=>false);
    log('Login prompt visible?', loggedOut);

    // Upload video
    log('Setting input files (video)...');
    const fileInput = page.locator('input[type=file]').first();
    await fileInput.waitFor({ state: 'attached', timeout: 15000 });
    await fileInput.setInputFiles(VIDEO);
    log('Video file set. Waiting 20s for upload/processing...');
    await page.waitForTimeout(20000);
    await page.screenshot({ path: SOCIAL + '/ig_step2.png' });
    log('After-upload screenshot saved: ig_step2.png');

    // Click through Next buttons (editing/cover -> share screen)
    let clickedNext = false;
    // Instagram primary "Next" button (top-right) appears after upload
    clickedNext = await clickButtonByText(page, [/^next$/i, /next/i], 'Next');
    if (clickedNext){
      log('Next clicked, waiting for share screen...');
      await page.waitForTimeout(8000);
      await page.screenshot({ path: SOCIAL + '/ig_step3.png' });
      log('After-Next screenshot saved: ig_step3.png');
    } else {
      log('No Next button found after upload (maybe already on share screen).');
      await page.screenshot({ path: SOCIAL + '/ig_step3.png' });
    }

    // Detect caption textarea
    const hasCaption = await page.locator('textarea[aria-label*="caption" i], textarea[placeholder*="caption" i], div[contenteditable="true"]').first().count();
    log('Caption field count:', hasCaption);

    // Prepare caption + hashtags text
    const caption = `Replies that never sleep. Follow-ups that never forget. 🚀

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

    const hashtags = `#ai #artificialintelligence #aiautomation #aitools #automation
#businessgrowth #digitalmarketing #technology #entrepreneur #startup
#realestate #realestatetech #smallbusinessowner #smebusiness
#entrepreneurmindset #startupindia #businessgrowthindia #aiagentsforbusiness
#aiagents #agenticai #futureofwork #reelitfeelit #nextgenmarketing`;

    const fullText = caption + '\n\n' + hashtags;

    let captionSet = false;
    if (hasCaption){
      captionSet = await fillCaption(page, fullText);
      await page.waitForTimeout(3000);
      await page.screenshot({ path: SOCIAL + '/ig_step4_caption.png' });
      log('After-caption screenshot saved: ig_step4_caption.png');
    } else {
      log('No caption field detected yet — will screenshot for inspection.');
      await page.screenshot({ path: SOCIAL + '/ig_step4_caption.png' });
    }

    // Detect final Share button (DO NOT CLICK — task: stop before publish)
    const shareVisible = await page.getByRole('button', { name: /^share$/i }).first().isVisible({ timeout: 3000 }).catch(()=>false);
    log('Final "Share" publish button visible?', shareVisible);

    // Final screenshot (publish screen, caption set, NOT published)
    await page.screenshot({ path: OUT, fullPage: false });
    log('FINAL screenshot saved:', OUT);

    // Report summary to stdout (parsed by parent)
    const summary = {
      url: page.url(),
      loggedOut,
      nextClicked: clickedNext,
      captionFieldCount: hasCaption,
      captionSet,
      shareButtonVisible: shareVisible,
      screenshot: OUT,
      captionSetText: captionSet ? 'YES' : 'NO',
      hashtagsCount: 23,
    };
    console.log('SUMMARY_JSON:' + JSON.stringify(summary));

  } catch (err) {
    console.error('ERROR:', err.message);
    try {
      const ctx = (await chromium.connectOverCDP('http://127.0.0.1:9222')).contexts()[0];
      const pg = ctx.pages()[0];
      await pg.screenshot({ path: SOCIAL + '/ig_error.png' });
      console.error('Error screenshot saved: ig_error.png');
    } catch(e){}
    process.exit(2);
  } finally {
    if (browser) { try { await browser.close(); } catch(e){} }
  }
})();
