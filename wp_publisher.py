import os, csv, glob, time, requests, base64
from dotenv import load_dotenv
load_dotenv()

WP_URL = os.getenv("WP_URL")
WP_USER = os.getenv("WP_USER")
WP_PASS = os.getenv("WP_APP_PASSWORD")
TRACKING = os.getenv("TRACKING_NUMBER", "(305) 555-0147")
TEL = "tel:+1" + "".join([c for c in TRACKING if c.isdigit()])

AUTH = base64.b64encode(f"{WP_USER}:{WP_PASS}".encode()).decode()
HEADERS = {"Authorization": f"Basic {AUTH}", "Content-Type": "application/json"}

def build_content(row):
    kw = row["keyword"]
    city = "Miami"
    for c in ["miami","dallas","houston","phoenix","atlanta","chicago","orlando","tampa"]:
        if c in kw.lower():
            city = c.title()
            break
    paa = [q.strip() for q in row.get("people_also_ask","").split("|") if q.strip()][:4]
    if not paa:
        paa = [f"How much does {kw} cost in {city}?", f"How fast can I get {kw} in {city}?", f"Is {kw} available 24/7 in {city}?", f"How do I choose the best {kw} in {city}?"]
    faq = "".join([f"<h3>{q}</h3><p>Call us now for a free quote for {kw} in {city}. Our local team is available 24/7 and can be at your location in under 60 minutes. Licensed, insured, rated 4.9 stars.</p>" for q in paa])
    btn = f'<div style="background:#ff0000;padding:20px;text-align:center;border-radius:10px;"><a href="{TEL}" style="color:#fff;font-size:22px;font-weight:bold;">CALL NOW - FREE QUOTE: {TRACKING}</a><p style="color:#fff;">Available 24/7 in {city}</p></div>'
    return f"<h1>{kw.title()} in {city} - 24/7 - Call Now</h1><p>Need <strong>{kw}</strong> in {city}? Our local team is available 24/7 with same-day service and free quotes.</p>{btn}<h2>Why Choose Us?</h2><ul><li>24/7 - Under 60 Minutes</li><li>Licensed & Insured</li><li>Free Quote - No Hidden Fees</li><li>4.9 Stars - 500+ Reviews</li></ul>{btn}<h2>Frequently Asked Questions</h2>{faq}<p>Serving {city} - Call <a href='{TEL}'>{TRACKING}</a> now.</p>{btn}"

def main():
    files = glob.glob("V3_SMART_GAPS_*.csv")
    if not files:
        print("No CSV found. Run ultimate_gap_finder_v3.py first")
        return
    latest = max(files, key=os.path.getctime)
    print(f"Using {latest}")
    with open(latest, encoding="utf-8") as f:
        rows = sorted(list(csv.DictReader(f)), key=lambda x: float(x.get("money_score",0) or 0), reverse=True)
    print(f"Building top 5 of {len(rows)}")
    for row in rows[:5]:
        slug = row["keyword"].replace(" ","-").lower()
        # Check exists
        check = requests.get(f"{WP_URL}/wp-json/wp/v2/pages?slug={slug}").json()
        if len(check) > 0:
            print(f"Skip exists: {slug}")
            continue
        payload = {"title": row.get("suggested_title", row["keyword"].title()), "slug": slug, "content": build_content(row), "status": "publish"}
        r = requests.post(f"{WP_URL}/wp-json/wp/v2/pages", headers=HEADERS, json=payload)
        if r.status_code in [200,201]:
            print(f"PUBLISHED: {row['keyword']} -> {WP_URL}/{slug}/")
        else:
            print(f"FAILED {row['keyword']}: {r.status_code} {r.text[:200]}")
        time.sleep(2)
    print("DONE")

if __name__ == "__main__":
    main()
