#!/usr/bin/env python3
"""Generate 50 SEO-optimized blog posts for QuickKitAI.com using OpenCode Zen API.

Strategy: Ask for content WITHOUT frontmatter (saves reasoning tokens),
then prepend frontmatter in the script.
"""

import urllib.request, json, os, time, sys, re

API_KEY = "sk-MLPOiMIdGnxlMHhBL8GVPKCUB3NBEMT8Bx2j2gr5VbROqaaaKvTdHxqW8d0ClbP7"
API_URL = "https://opencode.ai/zen/v1/chat/completions"
CONTENT_DIR = "/opt/data/quickkitai_mvp/content"

CLUSTERS = {
    "ai-agents-fundamentals": {
        "name": "AI Agents Fundamentals",
        "posts": [
            ("what-are-ai-agents-for-business", "What Are AI Agents for Business? A Complete Guide"),
            ("benefits-of-ai-agents-for-small-business", "Top Benefits of AI Agents for Small Business Owners in 2026"),
            ("how-ai-agents-work-with-llms", "How AI Agents Work With LLMs: The Tech Behind Intelligent Automation"),
            ("ai-agents-vs-chatbots-difference", "AI Agents vs Chatbots: Key Differences Every Business Should Know"),
            ("future-of-autonomous-ai-agents", "The Future of Autonomous AI Agents: What's Coming Next"),
        ]
    },
    "sales-revenue": {
        "name": "Sales & Revenue",
        "posts": [
            ("ai-sales-agent-benefits", "AI Sales Agent Benefits: How Automation Drives Revenue Growth"),
            ("automated-sales-outreach-using-ai", "Automated Sales Outreach Using AI: A Step-by-Step Guide"),
            ("ai-lead-qualification-automation", "AI Lead Qualification Automation: Qualify More Leads in Less Time"),
            ("increase-conversion-rates-with-ai", "How to Increase Conversion Rates With AI-Powered Sales Agents"),
            ("ai-sales-pipeline-management", "AI Sales Pipeline Management: Streamline Your Process From Lead to Close"),
        ]
    },
    "customer-support": {
        "name": "Customer Support",
        "posts": [
            ("ai-customer-service-agents", "AI Customer Service Agents: Transforming Support Operations"),
            ("24-7-customer-support-automation", "24/7 Customer Support Automation With AI: Always-On Service"),
            ("ai-support-ticket-handling", "AI Support Ticket Handling: Automate Triage, Routing, and Resolution"),
            ("reduce-response-time-with-ai", "Reduce Response Time With AI Agents: Metrics That Matter"),
            ("customer-experience-with-ai-agents", "Enhancing Customer Experience With AI Agents: Strategies That Work"),
        ]
    },
    "marketing-content": {
        "name": "Marketing & Content",
        "posts": [
            ("ai-marketing-automation-tools", "AI Marketing Automation Tools: The Complete Guide for 2026"),
            ("ai-content-creation-strategy", "AI Content Creation Strategy: Scale Your Content Without Sacrificing Quality"),
            ("personalized-marketing-with-ai", "Personalized Marketing With AI Agents: Hyper-Target at Scale"),
            ("ai-social-media-management", "AI Social Media Management: Automate Posts, Engagement, and Analytics"),
            ("email-marketing-automation-ai", "Email Marketing Automation With AI: From Sequences to Personalization"),
        ]
    },
    "operations-hr": {
        "name": "Operations & HR",
        "posts": [
            ("ai-workflow-automation-for-business", "AI Workflow Automation for Business: Eliminate Bottlenecks"),
            ("ai-employee-onboarding-assistant", "AI Employee Onboarding Assistant: Automate the First 90 Days"),
            ("automate-hr-tasks-with-ai", "Automate HR Tasks With AI: From Recruitment to Performance Reviews"),
            ("ai-meeting-scheduling-agent", "AI Meeting Scheduling Agent: End the Calendar Chaos"),
            ("business-process-automation-with-ai", "Business Process Automation With AI: A Strategic Framework"),
        ]
    },
    "crm-data": {
        "name": "CRM & Data",
        "posts": [
            ("ai-crm-integration-guide", "AI CRM Integration Guide: Supercharge Your Customer Relationships"),
            ("automated-data-entry-ai", "Automated Data Entry With AI: Eliminate Manual Keying Forever"),
            ("ai-customer-insights-analytics", "AI Customer Insights Analytics: Uncover Hidden Patterns in Your Data"),
            ("crm-lead-enrichment-with-ai", "CRM Lead Enrichment With AI: Turn Contacts Into Opportunities"),
            ("ai-data-cleaning-automation", "AI Data Cleaning Automation: Keep Your Database Accurate and Usable"),
        ]
    },
    "multi-agent-systems": {
        "name": "Multi-Agent Systems",
        "posts": [
            ("multi-agent-ai-architecture", "Multi-Agent AI Architecture: Building Intelligent Agent Ecosystems"),
            ("coordinating-multiple-ai-agents", "Coordinating Multiple AI Agents: Patterns for Reliable Automation"),
            ("ai-agent-collaboration-benefits", "AI Agent Collaboration Benefits: Why Teams of Agents Outperform Singles"),
            ("building-ai-agent-teams", "Building AI Agent Teams: Design Patterns for Multi-Agent Workflows"),
            ("agent-orchestration-tools", "Agent Orchestration Tools: Compare the Best Platforms for 2026"),
        ]
    },
    "industry-specific": {
        "name": "Industry Specific",
        "posts": [
            ("ai-agents-for-ecommerce", "AI Agents for Ecommerce: Boost Sales, Reduce Returns, Delight Customers"),
            ("ai-agents-for-real-estate", "AI Agents for Real Estate: Automate Tours, Leads, and Follow-Ups"),
            ("ai-agents-for-healthcare", "AI Agents for Healthcare: Improving Patient Care and Admin Efficiency"),
            ("ai-agents-for-saas", "AI Agents for SaaS Companies: Drive Growth and Reduce Churn"),
            ("ai-agents-for-education", "AI Agents for Education: Personalized Learning at Scale"),
        ]
    },
    "technical-integration": {
        "name": "Technical & Integration",
        "posts": [
            ("how-to-integrate-ai-agents-with-existing-systems", "How to Integrate AI Agents With Existing Systems: A Practical Guide"),
            ("ai-agent-api-integration", "AI Agent API Integration: Connect Your Tools in Minutes"),
            ("custom-ai-agent-development", "Custom AI Agent Development: Build vs Buy Decision Framework"),
            ("no-code-ai-agent-builder", "No-Code AI Agent Builder: Deploy Intelligent Automation Without Developers"),
            ("ai-agent-security-best-practices", "AI Agent Security Best Practices: Protecting Your Business Data"),
        ]
    },
    "strategy-roi": {
        "name": "Strategy & ROI",
        "posts": [
            ("roi-of-ai-agents-for-business", "ROI of AI Agents for Business: Calculate Your Returns"),
            ("ai-agent-implementation-roadmap", "AI Agent Implementation Roadmap: From Pilot to Enterprise Scale"),
            ("measuring-ai-agent-performance", "Measuring AI Agent Performance: Key Metrics and KPIs"),
            ("ai-agent-pricing-models", "AI Agent Pricing Models: Per-Seat, Usage-Based, and Value-Based"),
            ("choosing-right-ai-agent-platform", "Choosing the Right AI Agent Platform: A Buyer's Checklist"),
        ]
    }
}

def body_word_count(content):
    """Count words in the body (excluding frontmatter)."""
    parts = content.split('---', 2)
    if len(parts) >= 3:
        body = parts[2]
    else:
        body = content
    return len(body.split())

def call_api(prompt, max_tokens=3500):
    """Call the OpenCode Zen API and return the generated text."""
    data = {
        'model': 'deepseek-v4-flash-free',
        'messages': [
            {"role": "system", "content": "You are an expert SEO content writer for QuickKitAI.com, a platform for AI agents for business. Write professionally using proper Markdown. Be factual, specific, and actionable. Do NOT include frontmatter or YAML. Never mention that you are an AI."},
            {"role": "user", "content": prompt}
        ],
        'max_tokens': max_tokens,
        'temperature': 0.7
    }
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(data).encode(),
        headers={
            'Authorization': f'Bearer {API_KEY}',
            'Content-Type': 'application/json',
            'User-Agent': 'OpenCode/1.0 (Zen Client)'
        }
    )
    resp = urllib.request.urlopen(req, timeout=180)
    result = json.loads(resp.read())
    msg = result['choices'][0]['message']
    content = msg.get('content', '') or ''
    reasoning = msg.get('reasoning_content', '') or ''
    
    # If content is empty but reasoning has content, extract from reasoning
    if not content.strip() and reasoning.strip():
        # Reasoning content often contains "Thinking." prefix followed by analysis
        # Try to find the actual blog post within reasoning
        
        # Strategy 1: Look for frontmatter (---) in reasoning
        fm_pattern = re.compile(r'^---\s*$', re.MULTILINE)
        fm_match = fm_pattern.search(reasoning)
        if fm_match:
            # Found frontmatter start - extract from there
            content = reasoning[fm_match.start():]
        else:
            # Strategy 2: Look for H1 heading
            h1_pattern = re.compile(r'^#\s', re.MULTILINE)
            h1_match = h1_pattern.search(reasoning)
            if h1_match:
                content = reasoning[h1_match.start():]
            else:
                # Strategy 3: Look for double newline followed by content that looks like a post
                # Find where the thinking ends and the actual content begins
                # Often after "Let's write the post now" or similar markers
                markers = [
                    r'Write the (post|article|content)',
                    r'(Here|Below) is (the|your)',
                    r'(Sure|Certainly|Absolutely|Of course).*?(here|below)',
                    r'Output:',
                    r'Final Output:',
                ]
                found = False
                for marker in markers:
                    m = re.search(marker, reasoning, re.IGNORECASE)
                    if m:
                        # Try to find content after this marker
                        post_marker = reasoning[m.end():].strip()
                        # Check if there's a heading or substantial text
                        if len(post_marker) > 200:
                            content = post_marker
                            found = True
                            break
                
                if not found:
                    # Strategy 4: Just use everything after the first section of reasoning
                    # Split on numbered bullet or similar structure change
                    lines = reasoning.split('\n')
                    content_lines = []
                    in_thinking = True
                    for line in lines:
                        if in_thinking and line.strip().startswith(('1.', '2.', '3.', '4.', '5.')):
                            continue
                        if in_thinking and line.strip().startswith(('*', '-')) and 'tool' in line.lower():
                            continue
                        if in_thinking and '###' not in line and '##' not in line:
                            # Check if this line could be the start of the actual post
                            if line.strip().startswith('#') and not line.strip().startswith('###'):
                                in_thinking = False
                                content_lines.append(line)
                                continue
                            if not in_thinking:
                                content_lines.append(line)
                        else:
                            in_thinking = False
                            content_lines.append(line)
                    
                    if content_lines:
                        content = '\n'.join(content_lines)
                    else:
                        # Last resort: use the last 80% of reasoning (skip the planning)
                        total_len = len(reasoning)
                        content = reasoning[total_len // 3:]
        
        # If we got content from reasoning, count words
        if content.strip():
            print(f"(extracted {len(content.split())}w from reasoning)", end=" ", flush=True)
    
    return content.strip()

def build_prompt(cluster_name, cluster_title, slug, title):
    """Build a prompt that asks for just the blog post body (no frontmatter)."""
    keyword = slug.replace('-', ' ')
    
    return f"""Write an SEO-optimized blog post about "{title}" for QuickKitAI.com.

Topic: {title}
Main keyword: {keyword}
Category: {cluster_title}

Requirements:
- Write 600-800 words of professional, well-researched content
- Start with an H1 heading: # {title}
- Use H2 (##) and H3 (###) subheadings for structure
- Include specific, actionable advice with concrete examples
- Professional but conversational business tone
- Mention QuickKitAI.com naturally 2-3 times as a solution for building AI agents
- End with a strong conclusion paragraph
- Write ONLY the blog post content. NO frontmatter, NO YAML, NO meta instructions, NO notes about your writing process.

The complete post:"""

def save_post(filepath, content):
    """Save a blog post to disk."""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, 'w') as f:
        f.write(content)

def make_frontmatter(title, keyword, cluster_key, slug, body_text):
    """Create YAML frontmatter."""
    # Take first 150 chars of body as meta description hint
    clean_body = body_text.replace('"', "'").replace('\n', ' ').strip()
    # Generate a decent meta from the first 2 sentences
    sentences = clean_body.split('. ')
    meta_base = '. '.join(sentences[:2]) if len(sentences) >= 2 else clean_body[:200]
    meta = meta_base[:158]
    
    return f"""---
title: "{title}"
keyword: "{keyword}"
date: 2026-07-22
cluster: "{cluster_key}"
slug: "{slug}"
meta: "{meta}"
word_count: ~700
---

"""

def generate_post(cluster_key, cluster_title, slug, title):
    """Generate and save a single blog post."""
    filepath = os.path.join(CONTENT_DIR, f"post-{cluster_key}-{slug}.md")
    
    # Skip if already exists and has content
    if os.path.exists(filepath):
        with open(filepath) as f:
            existing = f.read()
        wc = body_word_count(existing)
        if wc >= 400:
            print(f"  [SKIP] {slug} (exists, {wc} words)")
            return True
        else:
            print(f"  [REGEN] {slug} (existing was {wc} words)")
    
    print(f"  [GEN]  {slug}...", end=" ", flush=True)
    try:
        prompt = build_prompt(cluster_key, cluster_title, slug, title)
        body = call_api(prompt, max_tokens=3500)
        
        if not body.strip():
            print("(EMPTY - retrying once)")
            time.sleep(3)
            body = call_api(prompt, max_tokens=4000)
        
        if not body.strip():
            print("[FAILED - empty response]")
            return False
        
        # Strip any frontmatter the model might have included
        if body.startswith('---'):
            parts = body.split('---', 2)
            if len(parts) >= 3:
                body = parts[2].strip()
        
        # Ensure the body starts with H1
        keyword = slug.replace('-', ' ')
        frontmatter = make_frontmatter(title, keyword, cluster_key, slug, body)
        
        if not body.startswith('# '):
            body = f"# {title}\n\n{body}"
        
        full_content = frontmatter + body
        wc = body_word_count(full_content)
        
        save_post(filepath, full_content)
        print(f"({wc} words)")
        return True
        
    except Exception as e:
        print(f"\n  [ERR]  {slug}: {e}")
        if hasattr(e, 'read'):
            try:
                print(f"  [BODY] {e.read().decode()[:200]}")
            except:
                pass
        return False

def main():
    total = sum(len(cluster['posts']) for cluster in CLUSTERS.values())
    print(f"=" * 60)
    print(f"  Generating {total} blog posts for QuickKitAI.com")
    print(f"  Target: {CONTENT_DIR}/")
    print(f"=" * 60)
    print()
    
    success = 0
    failed = 0
    skipped = 0
    call_count = 0
    retry_pool = []
    
    for cluster_key, cluster in CLUSTERS.items():
        cluster_title = cluster['name']
        posts = cluster['posts']
        print(f"\n{'─'*60}")
        print(f"  CLUSTER: {cluster_title} ({len(posts)} posts)")
        print(f"{'─'*60}")
        
        for i, (slug, title) in enumerate(posts):
            call_count += 1
            
            result = generate_post(cluster_key, cluster_title, slug, title)
            if result is None:
                skipped += 1
            elif result:
                success += 1
            else:
                failed += 1
                retry_pool.append((cluster_key, cluster_title, slug, title))
            
            # Sleep between API calls
            if result is True and call_count < total:
                print(f"     (sleep 3s)...")
                time.sleep(3)
        
        print()
    
    # Retry failed posts
    if retry_pool:
        print(f"\n{'─'*60}")
        print(f"  RETRYING {len(retry_pool)} FAILED POSTS")
        print(f"{'─'*60}")
        for cluster_key, cluster_title, slug, title in retry_pool:
            print(f"  [RETRY] {slug}...", end=" ", flush=True)
            try:
                prompt = build_prompt(cluster_key, cluster_title, slug, title)
                body = call_api(prompt, max_tokens=4000)
                if body.strip():
                    keyword = slug.replace('-', ' ')
                    frontmatter = make_frontmatter(title, keyword, cluster_key, slug, body)
                    if not body.startswith('# '):
                        body = f"# {title}\n\n{body}"
                    full_content = frontmatter + body
                    filepath = os.path.join(CONTENT_DIR, f"post-{cluster_key}-{slug}.md")
                    save_post(filepath, full_content)
                    wc = body_word_count(full_content)
                    print(f"({wc} words)")
                    success += 1
                    failed -= 1
                else:
                    print("[FAILED AGAIN]")
                time.sleep(3)
            except Exception as e:
                print(f"[ERR: {e}]")
    
    # Summary
    print(f"\n{'='*60}")
    print(f"  GENERATION COMPLETE")
    print(f"  Total attempted: {total}")
    print(f"  Success: {success} | Failed: {failed} | Skipped: {skipped}")
    print(f"{'='*60}")
    
    verify()

def verify():
    print(f"\n{'─'*60}")
    print(f"  VERIFICATION")
    print(f"{'─'*60}")
    all_files = sorted(os.listdir(CONTENT_DIR))
    post_files = [f for f in all_files if f.startswith('post-') and f.endswith('.md')]
    print(f"  Total post files: {len(post_files)}")
    print()
    
    total_words = 0
    low_count = []
    for f in post_files:
        fp = os.path.join(CONTENT_DIR, f)
        with open(fp) as fh:
            content = fh.read()
        wc = body_word_count(content)
        total_words += wc
        flag = "" if wc >= 500 else " <<< LOW"
        print(f"  {f[:65]:65s} {wc:>4}w{flag}")
        if wc < 500:
            low_count.append(f)
    
    avg = total_words // len(post_files) if post_files else 0
    print(f"\n  Total words: {total_words}")
    print(f"  Average words/post: {avg}")
    if low_count:
        print(f"\n  [!] LOW WORD COUNT ({len(low_count)}):")
        for f in low_count:
            print(f"      {f}")

if __name__ == "__main__":
    main()
