import sys, time, json, traceback
from playwright.sync_api import sync_playwright

PROFILE = "/opt/data/quickkitai_mvp/social/cdp_profile"
VIDEO = "/opt/data/quickkitai_mvp/social/qk_pika_audio_agent.mp4"
SHOT = "/opt/data/quickkitai_mvp/social/x_upload_result.png"

POST_TEXT = (
    "AI agents are taking over busywork in 2026. QuickKit AI gives small businesses "
    "a dashboard to build, run & monitor AI agents — no code, no complexity. "
    "Your business, automated. Start free → quickkitai.com"
)
HASHTAGS = "#AIAgents #AgenticAI #BusinessAutomation #AIAutomation #NoCode"

def log(*a):
    print(*a, flush=True)

result = {
    "logged_in": None,
    "text_set": False,
    "video_attached": False,
    "post_button_state": None,
    "error": None,
    "screenshot": SHOT,
}

with sync_playwright() as p:
    b = p.chromium.connect_over_cdp("http://127.0.0.1:9222")
    log("CDP connected. contexts:", len(b.contexts))
    ctx = b.contexts[0] if b.contexts else b.new_context()
    page = ctx.new_page()
    page.set_viewport_size({"width": 1280, "height": 1400})

    log("goto compose/post ...")
    page.goto("https://x.com/compose/post", wait_until="load", timeout=120000)
    time.sleep(8)

    # login check: look for the post textbox
    txt_box = None
    for sel in ['[data-testid="tweetTextarea_0"]', 'div[aria-label="Post text"]',
                '[contenteditable="true"][role="textbox"]']:
        try:
            if page.locator(sel).first.count() > 0:
                txt_box = sel
                break
        except Exception as e:
            pass

    if not txt_box:
        # maybe redirected to login
        url = page.url
        log("NO textbox found. current url:", url)
        result["logged_in"] = False
        result["error"] = "Textbox not found — possibly not logged in (url=%s)" % url
        page.screenshot(path=SHOT)
        print(json.dumps(result, indent=2))
        sys.exit(0)

    result["logged_in"] = True
    log("textbox found via:", txt_box)

    # Type the post text + hashtags
    box = page.locator(txt_box).first
    box.click()
    time.sleep(0.5)
    full = POST_TEXT + "\n" + HASHTAGS
    box.type(full, delay=10)
    time.sleep(1.5)

    # verify text content
    val = page.eval_on_selector(txt_box, "el => el.innerText") if False else None
    typed = box.inner_text()
    log("typed length:", len(typed), "contains link:", "quickkitai.com" in typed,
        "contains hashtags:", "#AIAgents" in typed and "#NoCode" in typed)
    result["text_set"] = ("quickkitai.com" in typed) and ("#AIAgents" in typed) and ("#NoCode" in typed)

    # Attach video via hidden file input
    try:
        fi = page.locator('input[type="file"]').first
        if fi.count() > 0:
            fi.set_input_files(VIDEO, timeout=20000)
            log("set_input_files called on file input")
            # wait for media to attach
            attached = False
            for _ in range(30):
                # media preview shows an <img>/<video> or alt text inside [data-testid="attachments"]
                if page.locator('[data-testid="attachments"] img, [data-testid="attachments"] video').count() > 0:
                    attached = True
                    break
                # also detect by removal of the file input being used / spinner
                time.sleep(1)
            result["video_attached"] = attached
            log("video_attached:", attached)
        else:
            result["video_attached"] = False
            result["error"] = (result["error"] or "") + " | no input[type=file] found"
            log("NO file input found")
    except Exception as e:
        result["video_attached"] = False
        result["error"] = (result["error"] or "") + " | attach error: %s" % e
        log("attach error:", repr(e))

    time.sleep(2)

    # Post button state
    try:
        pb = page.locator('[data-testid="tweetButtonInline"], [data-testid="tweetButton"]').first
        if pb.count() > 0:
            disabled = pb.is_disabled()
            result["post_button_state"] = "disabled" if disabled else "enabled"
            log("Post button state:", result["post_button_state"])
        else:
            result["post_button_state"] = "not_found"
            log("Post button NOT found")
    except Exception as e:
        result["post_button_state"] = "error: %s" % e
        log("post btn error:", repr(e))

    # FINAL screenshot — do NOT click Post
    page.screenshot(path=SHOT)
    log("screenshot saved:", SHOT)

print(json.dumps(result, indent=2))
