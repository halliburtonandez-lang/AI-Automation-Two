"""
FREE GAP FINDER - $0 - No API, No Credit Needed
Uses Google Autocomplete (free) + Bing SERP check (free)
Output: V3_SMART_GAPS_*.csv - Works with app.py dashboard + wp_publisher.py
Run: python free_gap_finder.py
"""
import csv, time, requests, re
from datetime import datetime
from urllib.parse import quote

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}

CATEGORIES = [
"emergency water damage restoration","roof repair","emergency plumber",
"hvac repair","auto insurance quotes","personal injury lawyer",
"solar panel installation","pest control","medicare plans","debt relief",
"mold removal","garage door repair","dui lawyer","tax relief",
"assisted living","drug rehab","window replacement","life insurance",
"biohazard cleanup","homeowners insurance"
]
BUYER_WORDS = ["best","near me","price","cost","hire","emergency","24 hour","free quote","how much"]
CITIES = ["miami","dallas","houston","phoenix","atlanta","orlando","tampa","chicago","denver","las vegas"]
WEAK = ["reddit.com","quora.com","facebook.com","youtube.com","yelp.com","pinterest.com","tiktok.com"]

def autocomplete(query):
    try:
        url = f"https://suggestqueries.google.com/complete/search?client=firefox&q={quote(query)}"
        r = requests.get(url, headers=HEADERS, timeout=10)
        data = r.json()
        return data[1] if len(data) > 1 else []
    except:
        return []

def check_serp_free(keyword):
    # Use Bing - less blocking than Google for scraping
    try:
        url = f"https://www.bing.com/search?q={quote(keyword)}&count=10"
        r = requests.get(url, headers=HEADERS, timeout=15)
        html = r.text.lower()
        weak_count = sum(1 for w in WEAK if w in html)
        # Check if exact keyword in title - rough check
        # If page has many weak sites, it's a gap
        has_exact = keyword.lower() in html[:5000]
        return weak_count, has_exact
    except Exception as e:
        return 0, False

def classify(kw):
    kw = kw.lower()
    if any(w in kw for w in ["near me","emergency","hire","24 hour","call","free quote"]):
        return "TRANSACTIONAL"
    if any(w in kw for w in ["best","price","cost","how much","top rated"]):
        return "COMMERCIAL"
    return "INFORMATIONAL"

def main():
    print("🆓 FREE GAP FINDER - $0 - Starting...")
    all_kws = set()
    # 1. Autocomplete - Category + Buyer + City
    for cat in CATEGORIES[:10]:  # First 10 to keep it fast & free
        print(f"Searching: {cat}")
        for city in CITIES[:3]:  # Top 3 cities first
            for bw in ["best","near me","emergency","cost"]:
                q = f"{cat} {bw} {city}"
                suggestions = autocomplete(q)
                for s in suggestions:
                    if any(b in s.lower() for b in BUYER_WORDS) and len(s) > 8:
                        all_kws.add(s.lower().strip())
                time.sleep(0.3)
        # Also without city
        for bw in ["best","near me","emergency"]:
            suggestions = autocomplete(f"{cat} {bw}")
            for s in suggestions:
                if any(b in s.lower() for b in BUYER_WORDS):
                    all_kws.add(s.lower().strip())
            time.sleep(0.3)

    print(f"Found {len(all_kws)} buyer ideas. Checking SERP for gaps (free)...")
    gaps = []
    # Check top 150 only to keep it fast
    for kw in list(all_kws)[:150]:
        intent = classify(kw)
        if intent == "INFORMATIONAL":
            continue
        weak, has_exact = check_serp_free(kw)
        no_page = (weak >= 3) or (not has_exact and weak >= 2)
        if not no_page:
            continue
        # Free version - estimate volume/CPC from keyword length & buyer intent
        # TRANSACTIONAL + "near me" + "emergency" = high value
        base_vol = 300
        if "near me" in kw: base_vol += 400
        if "emergency" in kw: base_vol += 300
        if "best" in kw: base_vol += 200
        base_cpc = 15
        if any(x in kw for x in ["lawyer","insurance","rehab","solar","damage"]): base_cpc = 35
        if any(x in kw for x in ["plumber","hvac","roof","mold"]): base_cpc = 22
        money = base_vol * base_cpc * (1 + weak/10)
        gaps.append({
            "keyword": kw, "volume": base_vol, "cpc": base_cpc, "competition": 0.3,
            "intent": intent, "trend": "STABLE", "weak_sites": weak, "no_page": True,
            "money_score": round(money,2), "people_also_ask": "",
            "category": kw, "suggested_title": f"{kw.title()} - Free Quote - Call Now",
            "estimated_revenue": round(money*0.1,2)
        })
        print(f"✅ GAP: {kw} | Weak {weak} | Est Money ${round(money)}")
        time.sleep(1)

    gaps = sorted(gaps, key=lambda x: x["money_score"], reverse=True)
    fname = f"V3_SMART_GAPS_{datetime.now().strftime('%Y-%m-%d')}.csv"
    if gaps:
        with open(fname, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=gaps[0].keys())
            w.writeheader(); w.writerows(gaps)
    print(f"\n✅ DONE. {len(gaps)} gaps saved to {fname}")
    print("TOP 10 TO BUILD:")
    for g in gaps[:10]:
        print(f"  ${g['money_score']} - {g['keyword']}")
    print("\nNext: python app.py -> open http://localhost:5000 to see dashboard")

if __name__ == "__main__":
    main()
