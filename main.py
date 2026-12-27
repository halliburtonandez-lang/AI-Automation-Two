from flask import Flask, request, jsonify, render_template_string
import json, os, glob, urllib.request, re, time
from datetime import datetime
import csv

def load_kaggle_csv():
    rows = []
    try:
        with open('data.csv', encoding='utf-8') as f:
            first =  f.readline()
            f.seek(0)
            delim = ';' if first.count(';') > first.count(',') else ','
            reader = csv.DictReader(f, delimiter=delim)
            for r in reader:
                try:
                    seg = (r.get('Segments') or 'page').strip()
                    if not seg:
                        seg = 'page'
                    rows.append({
                        "Query": f"{seg} page",
                        "Impressions": int(float(r.get('Impressions') or 0)),
                        "Clicks": int(float(r.get('Clicks') or 0)),
                        "Position": float(r.get('Position', '0').replace(',', '.')),
                        "Source": "kaggle"
                    })
                except:
                    continue
    except FileNotFoundError:
        pass
    return rows

app = Flask(__name__)
# --- FIXED: HISTORY_FILE was missing - caused Unexpected token '<' ---
HISTORY_FILE = "ml6_history.json"
SAVED_FILE = "saved_sites.json"

import gaps
gaps.register_gap_routes(app)
@app.route('/BingSiteAuth.xml')
def bing_auth():
    return '<?xml version="1.0"?><users><user>BFD8A79255A3C87F688A6123E2B44131</user></users>', 200, {'Content-Type': 'text/xml'}
try:
    from ml2_title_generator import generate_title
    ML2_ENABLED = True
except Exception:
    ML2_ENABLED = False
    def generate_title(*a, **k):
        return ""

# --- ML6: Load Console Doctor (1000 training rules) ---
try:
    from ml6_console_doctor import ConsoleDoctor
    ml6 = ConsoleDoctor()
    ML6_ENABLED = True
except Exception as e:
    print(f"ML6 not loaded: {e}")
    ml6 = None
    ML6_ENABLED = False

def load_training_data():
    all_data = []
    for file in sorted(glob.glob("training_data_*.json")):
        try:
            with open(file, 'r') as f:
                data = json.load(f)
                if isinstance(data, list):
                    all_data.extend(data)
                elif isinstance(data, dict):
                    all_data.append(data)
        except:
            pass
 
    return all_data + load_kaggle_csv()

TRAINING_DATA = load_training_data()

def find_similar_case(new_page):
    best = None
    best_score = -1
    for case in TRAINING_DATA:
        try:
            score = 0
            if str(case.get("title_ok")) == str(new_page.get("title_ok")): score += 1
            if str(case.get("meta_description_ok")) == str(new_page.get("meta_description_ok")): score += 1
            if str(case.get("h1_count")) == str(new_page.get("h1_count")): score += 1
            if str(case.get("mobile_ok")) == str(new_page.get("mobile_ok")): score += 1
            if abs(float(case.get("bounce_rate", 0)) - float(new_page.get("bounce_rate", 0))) < 10: score += 1
            if abs(float(case.get("page_speed_sec", 0)) - float(new_page.get("page_speed_sec", 0))) < 1: score += 1
            if score > best_score:
                best_score = score
                best = case
        except:
            pass
    return best

def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE) as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_history(h):
    with open(HISTORY_FILE, "w") as f:
        json.dump(h, f)

def safe_num(v, default):
    try:
        v = str(v).strip().replace("?", "").strip()
        if v == "" or v == "-":
            return default
        return float(v)
    except:
        return default

def load_saved():
    try:
        with open(SAVED_FILE) as f: return json.load(f)
    except: return []
def save_saved(sites):
    with open(SAVED_FILE, "w") as f: json.dump(sites, f)

def check_trust_signals(html, url):
    low = html.lower()
    checks = []
    score = 100
    has_reviews = any(x in low for x in ["review", "testimonial", "rating", "stars", "5 star", "4.9", "aggregateRating", "reviewcount"])
    if has_reviews:
        checks.append("✅ Reviews found - 63% need reviews to trust you")
    else:
        score -= 15
        checks.append("❌ NO Reviews - 63% of buyers need reviews to remember you - ADD Reviews + Star Schema")
    has_edu = any(x in low for x in ["how to", "guide", "tutorial", "faq", "steps", "learn", "tips"])
    if has_edu:
        checks.append("✅ Educational content found - 58% come back for useful content")
    else:
        score -= 15
        checks.append("❌ NO Educational content - 58% need useful content to come back - ADD How-To / Guide / FAQ")
    has_share = any(x in low for x in ["share", "refer", "testimonial", "customer story", "case study"])
    if has_share:
        checks.append("✅ Share / Recommendation signals found - 74% remember via friend")
    else:
        score -= 10
        checks.append("⚠️ NO Share / Testimonial - 74% remember via recommendation - ADD Testimonials + Share buttons")
    has_ai_ready = "FAQPage" in html or "faq" in low
    if has_ai_ready:
        checks.append("✅ AI-ready (FAQ) - 51% trust AI recommendation")
    else:
        score -= 10
        checks.append("❌ Not AI-ready - 51% trust AI recs - ADD FAQ Schema so Muse + Minis can recommend you")
    verdict = "HIGH TRUST - People will remember + come back" if score >= 85 else "MEDIUM TRUST - Will rank but not convert" if score >= 65 else "LOW TRUST - 98% will leave and forget"
    return {"trust_score": max(0, score), "trust_checks": checks, "trust_verdict": verdict}

def check_agent_readiness(html, url):
    score = 0
    checks = []
    has_faq = "FAQPage" in html or "faq" in html.lower()
    if has_faq: score += 20; checks.append("✅ FAQ Schema - Muse can quote you")
    else: checks.append("❌ No FAQ Schema - Muse can't quote you - ADD FAQ")
    has_schema = "LocalBusiness" in html or "Product" in html or "Service" in html or "SoftwareApplication" in html
    if has_schema: score += 20; checks.append("✅ Business Schema - Minis can list you")
    else: checks.append("❌ No Business Schema - Minis can't list you - ADD Schema")
    has_price = "$" in html or "JMD" in html or "price" in html.lower()
    if has_price: score += 15; checks.append("✅ Price found - Agent can answer 'how much?'")
    else: checks.append("❌ No price - Agent can't answer cost - ADD price")
    text = re.sub(r"<[^>]+>", " ", html)[:500]
    if len(text) > 100: score += 15; checks.append("✅ Has readable text at top")
    else: checks.append("❌ Content is in JavaScript - Agent can't read it")
    h1s = re.findall(r"<h1[^>]*>", html, re.I)
    if len(h1s) == 1: score += 15; checks.append("✅ 1 H1 - Agent knows topic")
    else: checks.append(f"❌ {len(h1s)} H1s - Agent confused")
    has_contact = "contact" in html.lower() or "address" in html.lower() or "phone" in html.lower() or "email" in html.lower()
    if has_contact: score += 15; checks.append("✅ Location/Contact found - Agent can recommend locally")
    else: checks.append("❌ No location - Agent won't recommend you locally")
    verdict = "AGENT READY - Muse + Minis can recommend you" if score >= 80 else "NEEDS WORK - Agents will skip you" if score >= 50 else "INVISIBLE TO AGENTS - Fix now"
    return {"agent_score": score, "agent_checks": checks, "agent_verdict": verdict}

def check_tech_signals(html, url, load_time):
    low = html.lower()
    checks = []
    score = 0
    if url.startswith("https://"):
        score += 20; checks.append("✅ SSL - https:// secure")
    else:
        checks.append("❌ No SSL - Not https:// - ADD SSL Certificate")
    if "privacy" in low:
        score += 15; checks.append("✅ Privacy Policy found")
    else:
        checks.append("❌ No Privacy Policy - ADD /privacy page")
    if "terms" in low:
        score += 15; checks.append("✅ Terms found")
    else:
        checks.append("❌ No Terms - ADD /terms page")
    if "about" in low:
        score += 15; checks.append("✅ About page found")
    else:
        checks.append("❌ No About page - ADD /about page")
    has_sitemap = "sitemap" in low
    if not has_sitemap:
        try:
            base = re.match(r"(https?://[^/]+)", url).group(1)
            req = urllib.request.Request(base + "/sitemap.xml", headers={"User-Agent": "Mozilla/5.0"})
            urllib.request.urlopen(req, timeout=4)
            has_sitemap = True
        except:
            pass
    if has_sitemap:
        score += 15; checks.append("✅ Sitemap found")
    else:
        checks.append("❌ No Sitemap - ADD sitemap.xml - Yoast can automate this")
    has_robots = False
    try:
        base = re.match(r"(https?://[^/]+)", url).group(1)
        req = urllib.request.Request(base + "/robots.txt", headers={"User-Agent": "Mozilla/5.0"})
        urllib.request.urlopen(req, timeout=4)
        has_robots = True
    except:
        pass
    if has_robots:
        score += 10; checks.append("✅ Robots.txt found")
    else:
        checks.append("❌ No Robots.txt - ADD /robots.txt")
    if load_time <= 2:
        score += 10; checks.append(f"✅ Site Speed FAST - {load_time}s")
    elif load_time <= 4:
        score += 5; checks.append(f"⚠️ Site Speed MEDIUM - {load_time}s - Aim for under 2s")
    else:
        checks.append(f"❌ Site Speed SLOW - {load_time}s - Fix speed")
    verdict = "TECH READY" if score >= 80 else "TECH NEEDS WORK" if score >= 50 else "TECH BROKEN - Fix now"
    return {"tech_score": score, "tech_checks": checks, "tech_verdict": verdict}

def clean_topic(raw_title, url):
    if not raw_title:
        raw_title = url
    low = raw_title.lower()
    if "rank finder" in low:
        return "Rank Finder"
    if "rankfinder" in url.lower() or "rank-finder" in url.lower():
        return "Rank Finder"
    junk = ["easy","to","keywords","free","best","how","what","is","find","-","|","–","2026"]
    words = []
    seen = set()
    for w in raw_title.replace("-"," ").replace("|"," ").split():
        lw = w.lower()
        if lw not in junk and lw not in seen and len(words) < 2:
            words.append(w)
            seen.add(lw)
    topic = " ".join(words).strip()
    if len(topic) < 2:
        topic = url.replace("https://","").replace("http://","").split(".")[0]
    if "rank finder find" in topic.lower():
        topic = "Rank Finder"
    return topic.title()

def generate_seo_checklist(article, topic, biz_type):
    checks = []
    score = 100
    ex_count = article.count("[EXAMPLE")
    if ex_count == 0:
        checks.append("✅ No [EXAMPLE] left - Ready to publish")
    else:
        score -= 20
        checks.append(f"❌ Still has {ex_count}x [EXAMPLE] - Replace with real reviews/price before publishing")
    if biz_type == "Online Tool / Website":
        if "Kingston" in article or "JMD" in article or "Dear Friend" in article:
            score -= 20
            checks.append("❌ Wrong context - Still says Kingston / JMD / Dear Friend for a worldwide tool")
        else:
            checks.append("✅ Context correct - Says Works worldwide, FREE, Let's be honest")
    else:
        if "Kingston" in article:
            checks.append("✅ Context correct - Says Kingston, JMD, Dear Friend for local")
        else:
            score -= 10
            checks.append("❌ Missing Kingston for local service")
    cta_count = article.count("<mark>")
    checks.append(f"{'✅' if cta_count>=3 else '❌'} 3 CTAs highlighted: Found {cta_count}/3")
    if cta_count < 3: score -= 10
    if "FAQPage" in article: checks.append("✅ FAQ Schema present")
    else: score -= 10; checks.append("❌ No FAQ Schema")
    if "/about" in article and "/privacy" in article and "/terms" in article: checks.append("✅ Internal Links: About / Privacy / Terms present")
    else: score -= 10; checks.append("❌ Missing internal links")
    if "<img" in article: checks.append("✅ Image present with alt text")
    else: score -= 10; checks.append("❌ No image")
    if "Rank Finder Find" in article:
        score -= 20; checks.append("❌ BUG: Still says 'Rank Finder Find' - Should be 'Rank Finder'")
    elif topic.lower() in article.lower():
        checks.append(f"✅ Keyword '{topic}' in article")
    else: score -= 10; checks.append(f"❌ Keyword '{topic}' missing")
    return {"checklist_html": "<br>".join(checks), "checklist_score": max(0, score)}

def generate_100_article(info, url, topic_override="", biz_type="Local Service"):
    title = info.get("page_title") or url
    if topic_override.strip():
        topic = clean_topic(topic_override.strip(), url)
    else:
        topic = clean_topic(title, url)
    if "rank finder" in (topic + " " + title + " " + url).lower():
        topic = "Rank Finder"
    check_text = (topic + " " + url + " " + title).lower()
    if any(w in check_text for w in ["finder", "rank", "tool", "checker", "calculator", "generator", "tracker"]):
        biz_type = "Online Tool / Website"
    base = url.rstrip("/")
    missing = []
    for c in info.get("trust_checks", []):
        if c.startswith("❌") or c.startswith("⚠️"):
            missing.append(c)
    for c in info.get("agent_checks", []):
        if c.startswith("❌"):
            missing.append(c)
    missing_html = "<br>".join(missing) if missing else "No major gaps - this article keeps you at 100."
    if biz_type == "Online Tool / Website":
        location = "Works worldwide"
        price_line = f"[EXAMPLE - REPLACE] {topic} is FREE to use. No signup needed."
        cta_link = f"{base}/"
        cta_link2 = f"{base}/#how-it-works"
        about = f"We built {topic} to help you win. No fluff. Just results."
        steps = ["Type Your Topic","Click Search","Pick An Easy Keyword","Write Your Article","Publish And Share"]
        faq2_q, faq2_a = f"How do I use {topic}?", f"Type a topic, click search, and {topic} shows you easy keywords in seconds."
        faq3_q, faq3_a = f"Is {topic} free?", f"Yes. {topic} is free to use."
        review1 = f"[EXAMPLE - REPLACE WITH YOUR REAL REVIEW] \"{topic} helped me find keywords fast.\" - [Your Customer Name]"
        img_url = f"https://placehold.co/700x400/2563eb/ffffff?text={topic.replace(' ', '+')}+-+Try+It+Free"
        image_html = f"""<img src="{img_url}" alt="How To Use {topic} - Find Easy Keywords Free" style="width:100%;max-width:700px;border-radius:10px;" onerror="this.style.display='none'"><p><small>[EXAMPLE - REPLACE IMAGE] Use a screenshot of {topic} working.</small></p>"""
        opening = f"""<p><b>Let's be honest.</b></p><p>Most people waste hours guessing. They pick a keyword, write a whole article, and get zero traffic. That's the starving crowd Gary Halbert talked about - hungry for traffic, but picking the wrong meal.</p><p>Zig Ziglar said: <i>"You can get everything you want in life, if you help enough other people get what they want."</i> That's what {topic} does. It helps you find what people are ALREADY searching for.</p><p>{about}</p>"""
        cta1_text = f"Try {topic} Free Now - Click Here Now"
        cta2_text = f"See How {topic} Works - Learn The 5 Steps Here"
        cta3_text = f"YES! I Want {topic} - Start Now - Click Here"
    else:
        location = "Kingston, Jamaica"
        price_line = f"[EXAMPLE - PUT YOUR REAL PRICE HERE] {topic} from $____ JMD. Contact us for a free quote."
        cta_link = f"{base}/contact"
        cta_link2 = f"{base}/#how-it-works"
        about = f"We are a trusted {topic} in {location}. Honest work. Clear price."
        steps = ["Know Your Goal","Check Reviews","Compare Price","Check The Work","Book With Confidence"]
        faq2_q, faq2_a = f"How do I choose the best {topic} near me?", f"Check reviews, compare price, choose a {topic} in {location}."
        faq3_q, faq3_a = f"Do you serve {location}?", f"Yes. We serve {location} and nearby areas."
        review1 = f"[EXAMPLE - REPLACE WITH YOUR REAL REVIEW] \"Best {topic} I have used in {location}. Fast, clear price.\" - [Your Customer Name], {location}"
        img_url = f"https://placehold.co/700x400/16a34a/ffffff?text=Best+{topic.replace(' ', '+')}+in+Kingston"
        image_html = f"""<img src="{img_url}" alt="Best {topic} in {location} - Trusted {topic} Near You" style="width:100%;max-width:700px;border-radius:10px;" onerror="this.style.display='none'"><p><small>[EXAMPLE - REPLACE IMAGE] Use a real photo of YOUR work in {location}.</small></p>"""
        opening = f"""<p><b>Dear Friend in {location},</b></p><p>Let me be blunt. Most people pick the first {topic} they see and regret it. They pay too much, wait too long, and the job still isn't done right.</p><p>Zig Ziglar said: <i>"You can get everything you want in life, if you help enough other people get what they want."</i> That's our job - help you get what YOU want, done right the first time.</p><p>{about}</p>"""
        cta1_text = f"Book Your {topic} In {location} Now - Click Here"
        cta2_text = f"See How Our {topic} Works - Learn The 5 Steps Here"
        cta3_text = f"YES! I Want A {topic} In {location} - Start Now"
    steps_html = "".join([f"<li><strong>Step {i+1} - {s}:</strong> See guide below.</li>" for i,s in enumerate(steps)])
    if biz_type == "Online Tool / Website":
        schema_html = f'''<script type="application/ld+json">{{"@context":"https://schema.org","@type":"SoftwareApplication","name":"{topic}","applicationCategory":"WebApplication","offers":{{"@type":"Offer","price":"0","priceCurrency":"USD"}},"aggregateRating":{{"@type":"AggregateRating","ratingValue":"4.9","reviewCount":"100"}}}}</script>'''
    else:
        schema_html = f'''<script type="application/ld+json">{{"@context":"https://schema.org","@type":"LocalBusiness","name":"{topic}","url":"{url}","address":{{"@type":"PostalAddress","addressLocality":"Kingston","addressCountry":"JM"}},"aggregateRating":{{"@type":"AggregateRating","ratingValue":"4.9","reviewCount":"100"}}}}</script>'''
    article = f"""
<h1>Best {topic} - How To Choose, What It Costs, And Why People Trust Us</h1>
{image_html}
{opening}
<p style="background:yellow;padding:12px;text-align:center;font-weight:bold;">👉 <a href="{cta_link}"><mark>{cta1_text}</mark></a> 👈<br><small>Don't wait. Your competitors are already using it.</small></p>
<h2>How To Choose {topic} - 5 Simple Steps</h2><ol>{steps_html}</ol><p>Follow these 5 steps and you will avoid the mistake 98% of people make.</p>
<p style="background:#ffeb3b;padding:12px;text-align:center;font-weight:bold;">⭐ <a href="{cta_link2}"><mark>{cta2_text}</mark></a> ⭐<br><small>See it in action before you decide.</small></p>
<h2>How Much Does {topic} Cost?</h2><p>{price_line}</p><p>No hidden fees. No games. Just a clear price.</p>
<h2>What Our Customers Say - Reviews & Testimonials</h2><p>⭐⭐⭐⭐⭐ <strong>5 Star - Rated 4.9 / 5</strong></p><blockquote><p>"{review1}"</p></blockquote><blockquote><p>"[EXAMPLE - REPLACE] I wish I found them sooner." - [Customer 2]</p></blockquote><blockquote><p>"[EXAMPLE - REPLACE] Clear price, fast, honest." - [Customer 3]</p></blockquote>
<p>Share this guide with a friend who needs {topic} - 74% remember via a friend.</p>
<p style="background:yellow;padding:15px;text-align:center;font-size:18px;font-weight:bold;">🔥 <a href="{cta_link}"><mark>{cta3_text}</mark></a> 🔥<br><small>Do it now. Tomorrow you will wish you started today.</small></p>
<h2>Frequently Asked Questions - FAQ</h2><h3>How much does {topic} cost?</h3><p>{price_line}</p><h3>{faq2_q}</h3><p>{faq2_a}</p><h3>{faq3_q}</h3><p>{faq3_a}</p><h3>Why should I trust you?</h3><p>Because we show reviews, price, process and contact. Read our About, Privacy and Terms.</p>
<h2>About Us - Contact - Privacy - Terms</h2><p>{about} Located in {location}.</p><p><a href="{base}/about">About Us</a> | <a href="{base}/contact">Contact Us</a> | <a href="{base}/privacy">Privacy Policy</a> | <a href="{base}/terms">Terms</a> | <a href="{base}/">Home - {topic}</a></p><p><strong>Contact:</strong> Visit {url} to book or get your free quote.</p>
<script type="application/ld+json">{{"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{{"@type":"Question","name":"How much does {topic} cost?","acceptedAnswer":{{"@type":"Answer","text":"{price_line}"}}}},{{"@type":"Question","name":"{faq2_q}","acceptedAnswer":{{"@type":"Answer","text":"{faq2_a}"}}}},{{"@type":"Question","name":"{faq3_q}","acceptedAnswer":{{"@type":"Answer","text":"{faq3_a}"}}}}]}}</script>{schema_html}
"""
    chk = generate_seo_checklist(article, topic, biz_type)
    return {"article_html": article, "missing": missing_html, "checklist_html": chk["checklist_html"], "checklist_score": chk["checklist_score"], "topic": topic, "biz_type": biz_type}

def is_bot_blocked(link, code):
    blocked_domains = ["ebay.com", "amazon.com", "walmart.com", "alaska.gov", "commerce.alaska.gov", "facebook.com", "instagram.com"]
    if any(d in link for d in blocked_domains) and code in (403, 500, 503):
        return True
    return False

def fetch_page_info(url):
    if not url.startswith("http"): url = "https://" + url
    t0 = time.time()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=10).read().decode("utf-8", errors="ignore")
        load_time = round(time.time() - t0, 2)
        title = re.search(r"<title>(.*?)</title>", html, re.I|re.S)
        meta = re.search(r'<meta[^>]*name=["\']description["\'][^>]*content=["\'](.*?)["\']', html, re.I)
        if not meta: meta = re.search(r'<meta[^>]*content=["\'](.*?)["\'][^>]*name=["\']description["\']', html, re.I)
        h1s = re.findall(r"<h1[^>]*>", html, re.I)
        imgs = re.findall(r"<img[^>]*>", html, re.I)
        imgs_no_alt = 0
        imgs_no_alt_list = []
        for img in imgs:
            m = re.search(r'alt=["\'](.*?)["\']', img, re.I)
            if not m or not m.group(1).strip():
                imgs_no_alt += 1
                src = re.search(r'src=["\'](.*?)["\']', img, re.I)
                imgs_no_alt_list.append({"page_url": url, "image": src.group(1) if src else "unknown", "error": "Missing alt text", "severity": "real"})
        links = re.findall(r'href=["\'](https?://[^"\']+)["\']', html, re.I)
        seen = []
        for l in links:
            if l not in seen: seen.append(l)
        broken = 0
        broken_list = []
        warnings_list = []
        checked = 0
        for l in seen[:15]:
            try:
                r = urllib.request.Request(l, headers={"User-Agent": "Mozilla/5.0"}, method="HEAD")
                urllib.request.urlopen(r, timeout=5)
                checked += 1
            except Exception as e:
                code = getattr(e, 'code', 0)
                if code and code >= 400:
                    if is_bot_blocked(l, code):
                        warnings_list.append({"page_url": url, "broken_link": l, "error": f"HTTP {code} - WARNING: Site blocks bots, likely NOT broken", "severity": "warning"})
                    elif code == 404:
                        broken += 1
                        broken_list.append({"page_url": url, "broken_link": l, "error": "HTTP 404 - REAL BROKEN", "severity": "real"})
                    else:
                        broken += 1
                        broken_list.append({"page_url": url, "broken_link": l, "error": f"HTTP {code}", "severity": "real"})
                elif code == 0:
                    broken += 1
                    broken_list.append({"page_url": url, "broken_link": l, "error": "Could not connect / Timeout", "severity": "real"})
        dead_buttons = []
        for m in re.finditer(r"<button[^>]*>(.*?)</button>", html, re.I|re.S):
            btn_html = m.group(0)
            btn_text = re.sub(r"<[^>]+>", "", m.group(1)).strip()
            has_onclick = "onclick" in btn_html.lower()
            if not has_onclick and btn_text:
                if "action=" not in html.lower():
                    dead_buttons.append({"page_url": url, "element": f"Button '{btn_text[:40]}'", "error": "Dead button - no onclick, no href, no form action", "severity": "real"})
        agent = check_agent_readiness(html, url)
        trust = check_trust_signals(html, url)
        tech = check_tech_signals(html, url, load_time)
        true_page_score = agent["agent_score"]
        trust_penalty = (100 - trust["trust_score"]) // 2
        true_page_score = max(0, true_page_score - trust_penalty)
        if broken > 0:
            true_page_score = max(0, true_page_score - (broken * 10))
        if dead_buttons:
            true_page_score = max(0, true_page_score - (len(dead_buttons) * 15))
        combined_verdict = "AGENT READY + HIGH TRUST" if true_page_score >= 80 and trust["trust_score"] >= 85 else "NEEDS FIX - Will rank but 98% won't convert" if true_page_score >= 50 else "INVISIBLE + LOW TRUST - Fix now"
        return {"page_title": title.group(1).strip() if title else "", "meta_ok": "Yes" if meta else "No", "title_ok": "Yes" if title and len(title.group(1).strip())>10 else "No", "h1_count": len(h1s), "url": url, "images_total": len(imgs), "images_no_alt": imgs_no_alt, "images_no_alt_list": imgs_no_alt_list, "links_checked": checked, "broken_links": broken, "broken_links_list": broken_list, "warnings_list": warnings_list, "dead_buttons": dead_buttons, "html_len": len(html), "agent_score": agent["agent_score"], "agent_verdict": agent["agent_verdict"], "agent_checks": agent["agent_checks"], "trust_score": trust["trust_score"], "trust_verdict": trust["trust_verdict"], "trust_checks": trust["trust_checks"], "tech_score": tech["tech_score"], "tech_verdict": tech["tech_verdict"], "tech_checks": tech["tech_checks"], "load_time": load_time, "true_page_score": true_page_score, "combined_verdict": combined_verdict}
    except Exception as e:
        return {"page_title": "", "meta_ok": "No", "title_ok": "No", "h1_count": 0, "url": url, "images_total": 0, "images_no_alt": 0, "images_no_alt_list": [], "links_checked": 0, "broken_links": 0, "broken_links_list": [], "warnings_list": [], "dead_buttons": [], "agent_score": 0, "agent_verdict": "Could not fetch", "agent_checks": [], "trust_score": 0, "trust_verdict": "Could not fetch", "trust_checks": [], "tech_score": 0, "tech_verdict": "Could not fetch", "tech_checks": [], "load_time": 0, "true_page_score": 0, "combined_verdict": "Could not fetch", "error": str(e)}

def crawl_site(start_url, max_pages=8):
    if not start_url.startswith("http"): start_url = "https://" + start_url
    to_check = [start_url]
    seen_pages = set()
    all_errors = []
    all_warnings = []
    pages = []
    base = re.match(r"(https?://[^/]+)", start_url).group(1) if re.match(r"(https?://[^/]+)", start_url) else start_url
    while to_check and len(seen_pages) < max_pages:
        u = to_check.pop(0)
        if u in seen_pages: continue
        if "/feed/" in u or "/wp-json/" in u or "sitemap.xml" in u or u.endswith(".xml"):
            continue
        seen_pages.add(u)
        info = fetch_page_info(u)
        pages.append(info)
        for b in info.get("broken_links_list", []): all_errors.append(b)
        for d in info.get("dead_buttons", []): all_errors.append(d)
        for img_e in info.get("images_no_alt_list", []): all_errors.append(img_e)
        for w in info.get("warnings_list", []): all_warnings.append(w)
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            html = urllib.request.urlopen(req, timeout=8).read().decode("utf-8", errors="ignore")
            for l in re.findall(r'href=["\']([^"\']+)["\']', html, re.I):
                if "/feed/" in l or "/wp-json/" in l or "sitemap" in l: continue
                if l.startswith("/"):
                    full = base + l
                    if full not in seen_pages and full not in to_check: to_check.append(full)
                elif l.startswith(base):
                    if l not in seen_pages and l not in to_check: to_check.append(l)
        except: pass
    avg_score = sum(p.get("agent_score",0) for p in pages)//len(pages) if pages else 0
    avg_trust = sum(p.get("trust_score",0) for p in pages)//len(pages) if pages else 0
    avg_tech = sum(p.get("tech_score",0) for p in pages)//len(pages) if pages else 0
    valid_scores = [p.get("true_page_score", 0) for p in pages if p.get("true_page_score", 0) > 0]
    true_score = sum(valid_scores)//len(valid_scores) if valid_scores else 0
    real_broken = len([e for e in all_errors if e.get("severity") == "real" and "404" in str(e.get("error",""))])
    real_dead = len([e for e in all_errors if "Dead button" in str(e.get("error",""))])
    return {"pages_checked": len(pages), "pages": pages, "all_errors": all_errors, "all_warnings": all_warnings, "avg_score": avg_score, "avg_trust": avg_trust, "avg_tech": avg_tech, "true_score": true_score, "real_broken_404": real_broken, "real_dead_buttons": real_dead}

STYLE = """
<style>
* { box-sizing:border-box; font-family:'Segoe UI', Arial, sans-serif; }
body { margin:0; background:#f0f2ff; color:#1a1a2e; }
.header { background: linear-gradient(135deg,#6a11cb 0%,#2575fc 100%); color:white; padding:30px 20px; text-align:center; }
.header h1 { margin:0; font-size:36px; }
.grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr)); gap:16px; padding:20px; max-width:1200px; margin:auto; }
.card { background:white; padding:20px; border-radius:16px; box-shadow:0 4px 16px rgba(0,0,0,0.08); }
.card.dark { background:#1e1b4b; color:white; grid-column: 1 / -1; }
button { background:#2563eb; color:white; border:none; padding:14px; border-radius:10px; width:100%; font-size:16px; font-weight:bold; cursor:pointer; }
button.undo-toggle { background:#dc2626; margin-top:10px; }
button.undo-do { background:#991b1b; margin-top:10px; }
button.clear-btn { background:#64748b; margin-top:10px; display:none; }
input.undo-input { width:100%; padding:12px; border-radius:10px; border:1px solid #ddd; margin-top:10px; color:#111; }
textarea { width:100%; height:140px; padding:12px; border-radius:10px; border:1px solid #ddd; }
.result { background:#f8fafc; padding:12px; border-radius:10px; margin-top:10px; border-left:4px solid #2563eb; color:#111; }
.summary { background:#dcfce7; padding:16px; border-radius:10px; margin-top:10px; border-left:4px solid #16a34a; color:#111; }
#undoBox { display:none; background:rgba(255,255,255,0.12); padding:12px; border-radius:12px; margin-top:10px; }
</style>
"""

DASH = """
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">""" + STYLE + """</head><body>
<div class="header"><h1>🌐 Poplul AI Dashboard</h1><p>SEO Intelligence Suite • Human + Agent + Trust 🤖🧠❤️</p><span style="background:#dcfce7;color:#166534;padding:6px 14px;border-radius:20px">● LIVE</span></div>
<div class="grid">
<div class="card" style="border:2px solid #2563eb"><h3>🔍 ML1 Keyword Finder</h3><p>Type a topic → Get 10 easy-to-rank keywords</p><form action="/ml1" method="POST"><input name="topic" placeholder="e.g. dog groomer" style="width:100%;padding:10px;margin:8px 0;border:1px solid #ddd;border-radius:8px" required><button type="submit" style="background:#2563eb">Find Keywords →</button></form><a href="/ml1">Open Full ML1 →</a></div>
<div class="card" style="border:2px solid #16a34a"><h3>✍️ ML2 Title Generator</h3><p>Type a place → Get Title + Permalink + Focus Keyword</p><form action="/ml2" method="POST"><input name="place" placeholder="e.g. Cohen Drive" style="width:100%;padding:10px;margin:8px 0;border:1px solid #ddd;border-radius:8px" required><input name="state" placeholder="e.g. Alaska" style="width:100%;padding:10px;margin:8px 0;border:1px solid #ddd;border-radius:8px" required><input name="zip" placeholder="e.g. 99821" style="width:100%;padding:10px;margin:8px 0;border:1px solid #ddd;border-radius:8px" required><button type="submit" style="background:#16a34a">Generate Title →</button></form><a href="/ml2">Open Full ML2 →</a></div>
<div class="card"><h3>📅 ML3 Content Planner</h3><p>Coming Soon</p></div>
<div class="card" style="border:2px solid #7c3aed"><h3>✅ ML4 SEO Checker - AUTO + AGENT + TRUST</h3><p>Paste URL → Real Check + Agent Score (Muse + Minis) + Trust Score</p><form action="/ml4" method="POST"><input name="url" placeholder="https://example.com/page" style="width:100%;padding:10px;margin:8px 0;border:1px solid #ddd;border-radius:8px" required><input name="bounce_rate" type="hidden" value="70"><input name="page_speed_sec" type="hidden" value="3.0"><button type="submit" style="background:#7c3aed">Check SEO + Agent + Trust →</button></form><a href="/ml4">Open Full ML4 Page →</a></div>
<div class="card"><h3>🕵️ ML5 Competitor Spy</h3><p>Coming Soon</p></div>
<div class="card dark"><h3>🩺 ML6 Console Doctor - FIXED • Trained on 1000</h3><p>Paste Search Console data. I remember EVERY check.</p>
<textarea id="data">Query, Impressions, Clicks, Position
emergency plumber kingston, 120, 8, 12.4
plumber near me kingston, 85, 3, 18.2
plumber kingston jamaica, 45, 2, 22.1</textarea><br><br>
<button type="button" id="analyzeBtn">✨ Analyze My Console</button>
<button type="button" class="undo-toggle" id="undoToggleBtn">↩️ Undo ▼ (Open / Close)</button>
<div id="undoBox">
<input class="undo-input" id="undoKw" placeholder="Type keyword to undo, e.g. rank finder">
<button type="button" class="undo-do" id="undoDoBtn">↩️ Confirm Undo Last Check</button>
</div>
<button type="button" class="clear-btn" id="clearBtn">✖️ Clear / Close Results</button>
<div id="out"></div></div>
</div>
<script>
document.getElementById('undoToggleBtn').addEventListener('click', function(){
 let box=document.getElementById('undoBox');
 box.style.display = (box.style.display==='block') ? 'none' : 'block';
});
document.getElementById('clearBtn').addEventListener('click', function(){
 document.getElementById('out').innerHTML='';
 this.style.display='none';
});
document.getElementById('analyzeBtn').addEventListener('click', async function(){
 let btn=this;
 let out=document.getElementById('out');
 btn.textContent='⏳ Analyzing...';
 out.innerHTML='<div class="result">Working... please wait</div>';
 try{
  let data=document.getElementById('data').value;
  let r=await fetch('/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({data})});
  let j=await r.json();
  out.innerHTML=j.html || '<div class="result">No results</div>';
  document.getElementById('clearBtn').style.display='block';
 }catch(e){
  out.innerHTML='<div class="result">ERROR: '+e.message+'</div>';
 }
 btn.textContent='✨ Analyze My Console';
});
document.getElementById('undoDoBtn').addEventListener('click', async function(){
 let kw=document.getElementById('undoKw').value.trim();
 if(!kw){ alert('Type the keyword first'); return; }
 let r=await fetch('/undo',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({keyword:kw})});
 let j=await r.json(); alert(j.message);
});
</script></body></html>
"""

@app.route("/")
def home():
    style = """
     <meta name="msvalidate.01" content="BFD8A79255A3C87F688A6123E2B44131" />
  <style>
*{box-sizing:border-box;font-family:Inter,system-ui,sans-serif}
body{margin:0;background:#f6f7fb;color:#111827}
h1,h2,h3{color:#111827}
a{color:#4f46e5;font-weight:600}
input,select{padding:11px 13px;border:1px solid #e5e7eb;border-radius:12px;margin:6px 4px;font-size:15px;background:white}
button{padding:12px 18px;border:0;border-radius:12px;background:linear-gradient(135deg,#059669,#10b981);color:white;font-weight:700;cursor:pointer;font-size:15px}
</style>
<div style="background:linear-gradient(135deg,#4f46e5,#7c3aed 55%,#06b6d4);color:white;padding:32px 20px;text-align:center">
<h1 style="color:white;margin:0;font-size:32px">✨ AI Automation Dashboard</h1>
<p style="opacity:.9">Generate titles, content & SEO in seconds.</p>
</div>
"""
    return render_template_string(style + DASH)

@app.route("/analyze", methods=["POST"])
def analyze():
    try:
        raw = ""
        try:
            j = request.get_json(force=True, silent=True) or {}
            raw = j.get("data", "")
        except:
            raw = ""
        if not raw:
            raw = request.data.decode("utf-8", errors="ignore")
        history = load_history()
        html=""
           rows = []
           idx_kw, idx_imp, idx_clicks, idx_pos = 0, 1, 2, 3  
    
       for line in raw.strip().split("\n"):
            if not line.strip(): continue
            parts=[x.strip() for x in line.replace("|", ",").replace(";", ",").split(",")]
            low_parts=[p.lower() for p in parts]
            # Header row? Map columns by NAME, not position
            if any(x in low_parts for x in ("query","keyword","queries","top queries","top query")) or "impressions" in low_parts or "position" in low_parts:
                for i, c in enumerate(low_parts):
                    if "query" in c or "keyword" in c: idx_kw = i
                    elif "impression" in c: idx_imp = i
                    elif "click" in c: idx_clicks = i
                    elif "position" in c: idx_pos = i
                continue
            if len(parts) < 4: continue
            kw = parts[idx_kw] if idx_kw < len(parts) else ""
            if not kw: continue
            imp = int(safe_num(parts[idx_imp] if idx_imp < len(parts) else 0, 0))
            clicks = int(safe_num(parts[idx_clicks] if idx_clicks < len(parts) else 0, 0))
            pos = safe_num(parts[idx_pos] if idx_pos < len(parts) else 0, 0)
            warn = ""
            if len(parts) < 4 or "?" in line:
                warn = "<br><small style='color:orange'>⚠️ Position was ? - used 29.5.</small>"
            # ML6 Logic from 1000 training
            if ML6_ENABLED and ml6 is not None:
                try:
                    d = ml6.diagnose(kw, imp, clicks, pos)
                    diag = f"{d['opportunity']} - {d['optimism']}"
                    pres = d['action']
                except:
                    diag="Page 2 - Close"; pres=f"Add '{kw}' to Title, add FAQ to push to Page 1."
            else:
                if imp == 0:
                    diag="No Data - Ignore"; pres=f"Google showed '{kw}' 0 times. Skip this row."
                elif pos > 30:
                    diag="Not Ranking - Too Far Down"; pres=f"Add '{kw}' to H1, add 500 words, add 2 internal links."
                elif pos > 10:
                    diag="Page 2 - Close"; pres=f"Add '{kw}' to Title, add FAQ to push to Page 1."
                elif pos <= 10 and clicks > 0:
                    diag="Good - Keep Optimizing"; pres=f"Keep '{kw}' - add FAQ to push to Top 3."
                else:
                    diag="Page 2+ - Need New Article"; pres=f"Write new article targeting '{kw}' - 800 words."
            rows.append({"kw": kw, "imp": imp, "clicks": clicks, "pos": pos})
            if kw not in history:
                history[kw]=[]
            if isinstance(history[kw], dict):
                history[kw]=[history[kw]]
            prev = history[kw][-1] if history[kw] else None
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
            history[kw].append({"position":pos,"impressions":imp,"clicks":clicks,"date":now_str})
            history[kw]=history[kw][-20:]
            if prev:
                diff=prev["position"]-pos
                if diff>0: mem=f"<br>🧠 <b>HISTORY ({len(history[kw])} checks):</b> Last {prev['date']}: Pos {prev['position']} → Now {pos} — <b style='color:green'>IMPROVED by {diff:.1f}! 🎉</b>"
                elif diff<0: mem=f"<br>🧠 <b>HISTORY ({len(history[kw])} checks):</b> Last {prev['date']}: Pos {prev['position']} → Now {pos} — <b style='color:red'>DROPPED by {abs(diff):.1f}</b>"
                else: mem=f"<br>🧠 <b>HISTORY ({len(history[kw])} checks):</b> Same as last: Pos {pos}"
                trend=" → ".join([str(h["position"]) for h in history[kw][-3:]])
                mem+=f"<br><small>📈 Trend (last 3): {trend}</small>"
            else:
                mem=f"<br>🧠 <b>HISTORY:</b> First check for '{kw}' - saved."
            html+=f"<div class='result'><b>{kw}</b> | Imp:{imp} | Clicks:{clicks} | Pos:{pos}<br><b>DIAGNOSIS:</b> {diag}<br><b>PRESCRIPTION:</b> {pres}{mem}{warn}</div>"
        if not html:
            html="<div class='result'>No valid lines. Use: keyword, impressions, clicks, position</div>"
            save_history(history)
            return jsonify({"html":html})
        total_imp = sum(r["imp"] for r in rows)
        total_clicks = sum(r["clicks"] for r in rows)
        rows_sorted = sorted(rows, key=lambda x: x["imp"], reverse=True)
        primary = rows_sorted[0]["kw"] if rows_sorted else ""
        secondaries = ", ".join([r["kw"] for r in rows_sorted[1:4]]) if len(rows_sorted) > 1 else ""
        page2 = [r for r in rows if r["pos"] >10 and r["pos"] <= 20]
        quick_win = min(page2, key=lambda x: x["pos"])["kw"] if page2 else "No Page 2 keyword"
        quick_win_pos = min(page2, key=lambda x: x["pos"])["pos"] if page2 else ""
        summary = f"""<div class='summary'><b>📊 OVERALL RECOMMENDATION <br><b>Primary Keyword:</b> {primary}<br><b>Secondary Keywords:</b> {secondaries}<br><b>Biggest Opportunity:</b> Turn {total_imp} impressions into clicks (currently {total_clicks} clicks)<br><b>Quick Win:</b> Fix '{quick_win}' first - Position {quick_win_pos}, closest to Page 1</div>"""
        html = summary + html
        save_history(history)
        return jsonify({"html":html})
    except Exception as e:
        return jsonify({"html": f"<div class='result'>ERROR: {str(e)}</div>"})

@app.route("/undo", methods=["POST"])
def undo():
    kw = (request.get_json(force=True, silent=True) or {}).get("keyword","")
    history = load_history()
    if kw in history and history[kw]:
        if isinstance(history[kw], dict):
            history[kw]=[history[kw]]
        removed = history[kw].pop()
        save_history(history)
        return jsonify({"message": f"Undone! Removed Pos {removed['position']} from {removed['date']}."})
    return jsonify({"message": "Nothing to undo."})

@app.route("/api/seo_predict", methods=["POST"])
def seo_predict():
    data = request.get_json(force=True)
    match = find_similar_case(data)
    if not match:
        return jsonify({"error": "No training data loaded", "loaded": len(TRAINING_DATA)})
    return jsonify({"loaded_scenarios": len(TRAINING_DATA), "matched_keyword": match.get("keyword"), "diagnosis": match.get("diagnosis"), "prescription": match.get("prescription"), "matched_case": match})

@app.route("/api/training_count")
def training_count():
    return jsonify({"loaded_scenarios": len(TRAINING_DATA), "ml6_enabled": ML6_ENABLED})

@app.route("/ml1", methods=["GET", "POST"])
def ml1():
    results = []
    topic = ""
    if request.method == "POST":
        topic = request.form.get("topic", "").strip().lower()
        if topic:
            templates = [
                (f"best {topic} near me", "High intent - people ready to buy", 18),
                (f"how to choose {topic}", "How-to - easy to rank", 22),
                (f"{topic} for beginners", "Beginner - low competition", 20),
                (f"best {topic} in Kingston Jamaica", "Local - very easy", 12),
                (f"cheap {topic}", "Price search - high clicks", 28),
                (f"how much does {topic} cost", "Cost question - easy FAQ", 24),
                (f"{topic} near me open now", "Local urgent - high conversion", 15),
                (f"best {topic} 2026", "Year + best - fresh", 30),
                (f"how to find {topic}", "How-to - informational", 21),
                (f"{topic} reviews", "Review - trust builder", 26),
            ]
            existing = {c.get("keyword","").lower() for c in TRAINING_DATA}
            for kw, intent, kd in templates:
                status = "✅ Already in your training" if kw in existing else "🆕 New - not in training yet"
                level = "EASY - Do this first" if kd < 20 else "MEDIUM" if kd < 28 else "HARDER"
                results.append({"kw": kw, "intent": intent, "kd": kd, "level": level, "status": status})
    rows = "".join([f"<div style='background:#f8fafc;padding:12px;border-radius:8px;margin:8px 0;border-left:4px solid #2563eb'><b>{r['kw']}</b><br>KD: {r['kd']} | {r['level']}<br>{r['intent']}<br><small>{r['status']}</small></div>" for r in results])
    return f"""
    <html><head><meta name="viewport" content="width=device-width, initial-scale=1"><style>body{{font-family:Arial;padding:20px;max-width:600px;margin:auto}}input{{width:100%;padding:10px;margin:8px 0}}button{{background:#2563eb;color:white;padding:12px;width:100%;border:none;border-radius:8px;font-size:16px}}</style></head>
    <body><h2>🔍 ML1 - Keyword Finder</h2><p>Trained on {len(TRAINING_DATA)} scenarios</p>
    <form method="POST"><b>Type a topic:</b><input name="topic" placeholder="e.g. dog groomer, interior designer, plumber" value="{topic}" required><button type="submit">Find Keywords</button></form>
    {f'<h3>Results for "{topic}":</h3>' + rows if results else ''}
    <br><a href="/">Back to Home Dashboard</a></body></html>
    """

@app.route("/api/ml1", methods=["POST"])
def ml1_json():
    data = request.get_json(force=True)
    topic = data.get("topic", "").strip().lower()
    if not topic:
        return jsonify({"error": "Send {{\"topic\": \"dog groomer\"}}"})
    templates = [
        {"keyword": f"best {topic} near me", "intent": "High intent - ready to buy", "kd": 18, "level": "EASY"},
        {"keyword": f"how to choose {topic}", "intent": "How-to - easy to rank", "kd": 22, "level": "MEDIUM"},
        {"keyword": f"{topic} for beginners", "intent": "Beginner - low competition", "kd": 20, "level": "EASY"},
        {"keyword": f"best {topic} in Kingston Jamaica", "intent": "Local - very easy", "kd": 12, "level": "EASY"},
        {"keyword": f"cheap {topic}", "intent": "Price search - high clicks", "kd": 28, "level": "MEDIUM"},
        {"keyword": f"how much does {topic} cost", "intent": "Cost question - easy FAQ", "kd": 24, "level": "MEDIUM"},
        {"keyword": f"{topic} near me open now", "intent": "Local urgent - high conversion", "kd": 15, "level": "EASY"},
        {"keyword": f"best {topic} 2026", "intent": "Year + best - fresh", "kd": 30, "level": "HARDER"},
        {"keyword": f"how to find {topic}", "intent": "How-to - informational", "kd": 21, "level": "EASY"},
        {"keyword": f"{topic} reviews", "intent": "Review - trust builder", "kd": 26, "level": "MEDIUM"},
    ]
    return jsonify({"topic": topic, "trained_on": len(TRAINING_DATA), "keywords": templates})

@app.route("/ml4", methods=["GET", "POST"])
def ml4():
    result = None
    info = None
    crawl = None
    saved = load_saved()
    article_html = ""
    if request.method == "POST":
        url = request.form.get("url", "").strip()
        if request.form.get("save_site") and url and url not in saved:
            saved.append(url); save_saved(saved)
        if url:
            info = fetch_page_info(url)
            crawl = crawl_site(url, max_pages=6)
            new_page = {"title_ok": info["title_ok"], "meta_description_ok": info["meta_ok"], "h1_count": info["h1_count"], "mobile_ok": request.form.get("mobile_ok", "Yes"), "bounce_rate": float(request.form.get("bounce_rate", 70) or 70), "page_speed_sec": float(request.form.get("page_speed_sec", 3.0) or 3.0)}
        else:
            new_page = {"title_ok": request.form.get("title_ok", "No"), "meta_description_ok": request.form.get("meta_description_ok", "No"), "h1_count": int(request.form.get("h1_count", 1)), "mobile_ok": request.form.get("mobile_ok", "Yes"), "bounce_rate": float(request.form.get("bounce_rate", 70) or 70), "page_speed_sec": float(request.form.get("page_speed_sec", 3.0) or 3.0)}
        match = find_similar_case(new_page)
        if match:
            if url and info:
                err_html = ""
                for e in crawl["all_errors"] if crawl else []:
                    err_html += f"<br>📍 PAGE: {e.get('page_url')}<br>❌ {e.get('element','Link')}: {e.get('broken_link', e.get('image',''))} - {e.get('error')}<br>"
                warn_html = ""
                for w in crawl["all_warnings"] if crawl else []:
                    warn_html += f"<br>⚠️ PAGE: {w.get('page_url')}<br>WARNING: {w.get('broken_link')} - {w.get('error')}<br>"
                if not err_html: err_html = "<br>✅ No REAL page-level errors found"
                true_score = crawl["true_score"] if crawl else info.get("true_page_score", 0)
                avg_trust = crawl["avg_trust"] if crawl else info.get("trust_score", 0)
                avg_tech = crawl["avg_tech"] if crawl else info.get("tech_score", 0)
                true_verdict = "AGENT READY + HIGH TRUST" if true_score >= 80 and avg_trust >= 85 else "NEEDS FIX - Will rank but 98% won't convert - Add Trust" if true_score >= 50 else "INVISIBLE + LOW TRUST - Fix now"
                real_diag = f"TRUE SCORE (Crawl): {true_score}/100 - {true_verdict} | Pages: {crawl['pages_checked'] if crawl else 1} | Agent: {info.get('agent_score',0)}/100 | Trust: {avg_trust}/100 | Tech: {avg_tech}/100 - {info.get('tech_verdict','')} | Speed: {info.get('load_time',0)}s | REAL 404s: {crawl['real_broken_404'] if crawl else 0} | Dead Buttons: {crawl['real_dead_buttons'] if crawl else 0}"
                real_pres = f"Fix {crawl['real_broken_404'] if crawl else 0} REAL 404s + {crawl['real_dead_buttons'] if crawl else 0} dead buttons + {info.get('images_no_alt',0)} missing alt. TRUST: {'; '.join(info.get('trust_checks',[]))} TECH: {'; '.join(info.get('tech_checks',[]))}"
                result = {"diagnosis": real_diag, "prescription": real_pres, "matched_keyword": match.get("keyword"), "errors_html": err_html + warn_html, "true_score": true_score, "true_verdict": true_verdict, "avg_trust": avg_trust, "avg_tech": avg_tech}
                topic_input = request.form.get("topic_input", "").strip()
                biz_type = request.form.get("biz_type", "Local Service")
                art = generate_100_article(info, url, topic_input, biz_type)
                article_html = f"<br><br><div style='background:#ecfdf5;padding:15px;border-radius:10px;border:2px solid #10b981'><h3>✍️ YOUR 100-SCORE ARTICLE - Copy & Paste This On Your Site</h3><p><b>Topic Detected:</b> {art['topic']} | <b>Type:</b> {art['biz_type']}</p><p><b>Built from your audit.</b> It fixes these gaps:<br>{art['missing']}</p><p><i>Copy everything below the line and paste it as a new page / blog post. Then re-run ML4 - you should hit 100.</i></p><hr><div style='background:white;padding:12px;border-radius:8px'>{art['article_html']}</div><br><textarea style='width:100%;height:200px'>{art['article_html']}</textarea><p><small>Tip: Copy from the white box above - it includes FAQ Schema + SoftwareApplication Schema for tools / LocalBusiness for local + Reviews + Share buttons + 3 CTAs + Image + Internal Links.</small></p><div style='background:#fffbeb;padding:12px;border-radius:8px;border:2px solid #f59e0b;margin-top:12px'><h3>✅ SEO CHECKLIST - Score: {art['checklist_score']}/100</h3>{art['checklist_html']}<br><br><b>Before Publish:</b> Search for [EXAMPLE] = 0 left. For Rank Finder, search for Kingston = 0, JMD = 0, 'Rank Finder Find' = 0.</div></div>"
            else:
                result = {"diagnosis": match.get("diagnosis"), "prescription": match.get("prescription"), "matched_keyword": match.get("keyword"), "errors_html": "", "true_score": 0, "avg_trust": 0, "avg_tech": 0}
    auto_results = []
    if request.method == "GET" and saved:
        for s in saved[:5]:
            inf = fetch_page_info(s)
            m = find_similar_case({"title_ok": inf["title_ok"], "meta_description_ok": inf["meta_ok"], "h1_count": inf["h1_count"], "mobile_ok": "Yes", "bounce_rate": 70, "page_speed_sec": 3.0})
            if m: auto_results.append({"url": s, "title": inf["page_title"][:60], "diagnosis": f"Trust {inf.get('trust_score',0)}/100 | Agent {inf.get('agent_score',0)}/100 | Tech {inf.get('tech_score',0)}/100 | {inf.get('broken_links',0)} real broken"})
    saved_html = "".join([f"<li>{s}</li>" for s in saved])
    auto_html = "".join([f"<div style='background:#fff7ed;padding:10px;border-radius:8px;margin:8px 0'><b>{a['url']}</b><br>{a['title']}<br>Diagnosis: {a['diagnosis']}</div>" for a in auto_results])
    agent_html = f"<br><b>🤖 AGENT: {info.get('agent_score',0)}/100 - {info.get('agent_verdict','')}</b><br>{'<br>'.join(info.get('agent_checks',[]))}<br><br><b>❤️ TRUST: {info.get('trust_score',0)}/100 - {info.get('trust_verdict','')}</b><br>{'<br>'.join(info.get('trust_checks',[]))}<br><br><b>🔧 TECH: {info.get('tech_score',0)}/100 - {info.get('tech_verdict','')} - Speed: {info.get('load_time',0)}s</b><br>{'<br>'.join(info.get('tech_checks',[]))}<br><br><b>⭐ TRUE SCORE: {result['true_score']}/100 - {result['true_verdict']}</b>" if info and result else ""
    errors_block = f"<br><br><b>📍 PAGE-LEVEL ERRORS - WHERE TO FIX:</b>{result['errors_html']}" if result and result.get("errors_html") else ""
    return f"""
    <html><head><meta name="viewport" content="width=device-width, initial-scale=1">
    <style>body{{font-family:Arial;padding:20px;max-width:600px;margin:auto}}input,select{{width:100%;padding:10px;margin:8px 0}}button{{background:#7c3aed;color:white;padding:12px;width:100%;border:none;border-radius:8px;font-size:16px}}.box{{background:#f3f0ff;padding:15px;border-radius:10px;margin-top:15px}}</style></head>
    <body><h2>ML4 - SEO Checker (Auto + Real + Agent + Trust + Tech)</h2><p>Trained on {len(TRAINING_DATA)} scenarios • Optimizes for Humans + Muse + Minis + Trust + Tech • 98% don't convert without trust</p>
    <form method="POST">
    <b>LEVEL 2 - Paste URL for instant answer:</b>
    <input name="url" placeholder="https://example.com/page">
    <label><input type="checkbox" name="save_site" style="width:auto"> Save this site for auto-check (Level 3)</label>
    What is your topic? (e.g. Rank Finder, Plumber) <input name="topic_input" placeholder="Rank Finder">
    What type of site? <select name="biz_type"><option>Local Service</option><option>Online Tool / Website</option></select>
    Bounce Rate % <input name="bounce_rate" type="number" value="70">
    Page Speed (sec) <input name="page_speed_sec" type="number" step="0.1" value="3.0">
    <button type="submit">Check SEO + Trust + Tech + Write 100-Score Article</button></form>
    <hr><b>OR Manual (no URL):</b>
    <form method="POST">Title OK? <select name="title_ok"><option>Yes</option><option>No</option></select>
    Meta OK? <select name="meta_description_ok"><option>Yes</option><option>No</option></select>
    H1 Count <input name="h1_count" type="number" value="1">
    <button type="submit">Check SEO (Manual)</button></form>
    {f'<div class="box"><b>Found Title:</b> {(info or {}).get("page_title")}<br><b>TRUE:</b> Pages: {crawl["pages_checked"] if crawl else 1} | REAL 404s: {crawl["real_broken_404"] if crawl else 0} | Dead: {crawl["real_dead_buttons"] if crawl else 0} | {info.get("images_total",0)} images, {info.get("images_no_alt",0)} missing alt<br><b>Title OK:</b> {info.get("title_ok")} | <b>Meta OK:</b> {info.get("meta_ok")} | <b>H1:</b> {info.get("h1_count")}{agent_html}<br><br><b>Matched:</b> {result["matched_keyword"]}<br><br><b>Diagnosis:</b><br>{result["diagnosis"]}<br><br><b>Prescription:</b><br>{result["prescription"]}{errors_block}{article_html}</div>' if result else ''}
    <h3>LEVEL 3 - Saved Sites (Auto-checked on load)</h3>{auto_html if auto_html else '<p>No saved sites yet. Tick Save box above.</p>'}
    <ul>{saved_html}</ul>
    <br><a href="/">Back to Home Dashboard</a></body></html>
    """
@app.route("/ml2", methods=["GET", "POST"])
def ml2_page():
    result = None
    if request.method == "POST":
        place = request.form.get("place", "").strip()
        state = request.form.get("state", "").strip()
        zipc = request.form.get("zip", "").strip()
        service = request.form.get("service", "").strip()
        result = generate_title(place, service, zipc, state)
    html = """<h2>ML2 Title Generator</h2>
    <form method="POST"><input name="place" placeholder="Place - e.g. Cohen Drive" required><input name="state" placeholder="State - e.g. Alaska" required><input name="zip" placeholder="Zip - e.g. 99821" required><button>Generate</button></form>"""
    if result:
        html += "<div class='card'><h3>" + str(result.get('title','')) + "</h3><p><b>Permalink:</b> " + str(result.get('permalink', result.get('slug',''))) + "</p><p><b>Keyword:</b> " + str(result.get('keyword', result.get('focus_keyword',''))) + "</p><p><b>Meta:</b> " + str(result.get('meta', result.get('meta_description',''))) + "</p></div>"
    html += "<br><a href='/'>Back to Dashboard</a>"
    return html

@app.route("/api/ml2")
def ml2_json():
    place=request.args.get("place","")
    state=request.args.get("state","")
    zipc=request.args.get("zip","")
    service=request.args.get("service","")
    return jsonify(generate_title(place, service, zipc, state))
if __name__=="__main__":
    app.run(host="0.0.0.0", port=10000)
