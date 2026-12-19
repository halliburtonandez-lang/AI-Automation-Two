import os, csv, time, requests, base64
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

LOGIN = os.getenv("DATAFORSEO_LOGIN")
PASSWORD = os.getenv("DATAFORSEO_PASSWORD")
AUTH = base64.b64encode(f"{LOGIN}:{PASSWORD}".encode()).decode()
HEADERS = {"Authorization": f"Basic {AUTH}", "Content-Type": "application/json"}

CATEGORIES = [
"emergency water damage restoration","roof repair","emergency plumber",
"hvac repair","auto insurance quotes","personal injury lawyer",
"solar panel installation","pest control","medicare plans","debt relief",
"mold removal","garage door repair","dui lawyer","tax relief",
"assisted living","drug rehab","window replacement","life insurance",
"biohazard cleanup","homeowners insurance"
]

BUYER_WORDS = ["best","near me","price","cost","hire","emergency","24 hour","free quote","how much","top rated"]

def get_autocomplete(keyword):
    # Google autocomplete via DataForSEO Labs
    url = "https://api.dataforseo.com/v3/dataforseo_labs/google/keyword_suggestions/live"
    payload = [{"keyword": keyword, "location_code": 2840, "language_code": "en", "include_seed_keyword": True, "limit": 20}]
    try:
        r = requests.post(url, headers=HEADERS, json=payload, timeout=30)
        data = r.json()
        out = []
        if data.get("tasks") and data["tasks"][0].get("result"):
            for item in data["tasks"][0]["result"]:
                out.append(item.get("keyword",""))
        return out
    except Exception as e:
        print(f"Error {keyword}: {e}")
        return []

def get_keyword_data(keywords):
    url = "https://api.dataforseo.com/v3/dataforseo_labs/google/keyword_overview/live"
    # DataForSEO max 1000 per call, we do 100 at a time
    results = {}
    for i in range(0, len(keywords), 100):
        batch = keywords[i:i+100]
        payload = [{"keywords": batch, "location_code": 2840, "language_code": "en"}]
        try:
            r = requests.post(url, headers=HEADERS, json=payload, timeout=30)
            data = r.json()
            if data.get("tasks") and data["tasks"][0].get("result"):
                for item in data["tasks"][0]["result"]:
                    kw = item.get("keyword","")
                    info = item.get("keyword_info",{})
                    results[kw] = {
                        "volume": info.get("search_volume",0),
                        "cpc": info.get("cpc",0),
                        "competition": info.get("competition",1),
                        "history": info.get("monthly_searches",[])
                    }
        except Exception as e:
            print(f"Data error: {e}")
        time.sleep(1)
    return results

def get_serp(keyword):
    url = "https://api.dataforseo.com/v3/serp/google/organic/live/advanced"
    payload = [{"keyword": keyword, "location_code": 2840, "language_code": "en", "device": "desktop", "os": "windows", "depth": 10}]
    try:
        r = requests.post(url, headers=HEADERS, json=payload, timeout=30)
        data = r.json()
        if data.get("tasks") and data["tasks"][0].get("result") and data["tasks"][0]["result"][0].get("items"):
            items = data["tasks"][0]["result"][0]["items"]
            weak = ["reddit.com","quora.com","facebook.com","youtube.com","yelp.com","pinterest.com"]
            weak_count = sum(1 for it in items if any(w in it.get("domain","") for w in weak))
            exact_title = any(keyword.lower() in it.get("title","").lower() for it in items)
            paa = []
            for it in items:
                if it.get("type") == "people_also_ask":
                    for q in it.get("items",[])[:4]:
                        paa.append(q.get("title",""))
            return weak_count, exact_title, paa
        return 0, False, []
    except:
        return 0, False, []

def classify_intent(kw):
    kw = kw.lower()
    if any(w in kw for w in ["near me","emergency","hire","24 hour","call","free quote"]):
        return "TRANSACTIONAL"
    if any(w in kw for w in ["best","price","cost","how much","top rated","compare"]):
        return "COMMERCIAL"
    return "INFORMATIONAL"

def trend_status(history):
    if not history or len(history) < 6:
        return "STABLE"
    last3 = sum(x.get("search_volume",0) for x in history[-3:])
    prev3 = sum(x.get("search_volume",0) for x in history[-6:-3])
    if prev3 == 0: return "STABLE"
    change = (last3 - prev3) / prev3
    if change >= 0.25: return "RISING"
    if change <= -0.25: return "FALLING"
    return "STABLE"

def main():
    print("🚀 V3 SMART FINDER STARTING...")
    all_keywords = set()
    for cat in CATEGORIES:
        print(f"Searching: {cat}")
        for bw in BUYER_WORDS[:3]:
            seeds = get_autocomplete(f"{cat} {bw}")
            all_keywords.update(seeds)
            time.sleep(0.5)
        all_keywords.update(get_autocomplete(cat))
    # Filter buyer only
    buyer_kws = [k for k in all_keywords if any(w in k.lower() for w in BUYER_WORDS) and len(k) > 5]
    print(f"Found {len(buyer_kws)} buyer keywords. Getting data...")
    data = get_keyword_data(buyer_kws)
    gaps = []
    for kw, d in data.items():
        vol = d["volume"]; cpc = d["cpc"]; comp = d["competition"]
        if vol < 100 or cpc < 5 or comp > 0.5:
            continue
        trend = trend_status(d["history"])
        if trend == "FALLING":
            continue
        intent = classify_intent(kw)
        if intent == "INFORMATIONAL":
            continue
        # SERP check - only for top candidates to save money
        if vol < 200 and cpc < 10:
            continue
        weak, exact, paa = get_serp(kw)
        no_page = (weak >= 4) or (not exact and weak >= 2)
        if not no_page:
            continue
        trend_bonus = 1.5 if trend == "RISING" else 1.0
        money = vol * cpc * (1 - comp) * (1 + weak/10) * trend_bonus
        gaps.append({
            "keyword": kw, "volume": vol, "cpc": cpc, "competition": comp,
            "intent": intent, "trend": trend, "weak_sites": weak,
            "no_page": True, "money_score": round(money,2),
            "people_also_ask": " | ".join(paa),
            "category": kw, "suggested_title": f"{kw.title()} - Free Quote - Call Now",
            "estimated_revenue": round(money*0.1,2)
        })
        print(f"✅ GAP: {kw} | Vol {vol} CPC ${cpc} Money {round(money)} Trend {trend}")
        time.sleep(1)
    gaps = sorted(gaps, key=lambda x: x["money_score"], reverse=True)
    fname = f"V3_SMART_GAPS_{datetime.now().strftime('%Y-%m-%d')}.csv"
    with open(fname, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=gaps[0].keys() if gaps else ["keyword"])
        w.writeheader()
        w.writerows(gaps)
    print(f"\n✅ DONE. Saved {len(gaps)} gaps to {fname}")
    print("TOP 20 TO BUILD:")
    for g in gaps[:20]:
        print(f"  ${g['money_score']} - {g['keyword']} ({g['trend']})")

if __name__ == "__main__":
    main()
