# ads_tool.py - Pull ALL + Score + Create New Ads
# Categories: Health, Wealth, Happiness, Relationship, Software Tools, AI Tools, Pay Per Call

import os, csv, json, random, glob

# 1. YOUR 7 CATEGORIES
CATEGORIES = {
    "Health": ["weight loss", "sleep", "pain", "energy", "fitness"],
    "Wealth": ["money", "income", "business", "crypto", "job"],
    "Happiness": ["mindset", "confidence", "stress", "motivation", "anxiety"],
    "Relationship": ["dating", "marriage", "breakup", "love"],
    "Software Tools": ["checker", "calculator", "converter", "tool", "finder"],
    "AI Tools": ["ai writer", "ai image", "ai checker", "ai chat", "ai tool"],
    "Pay Per Call": ["plumber", "lawyer", "roof", "hvac", "dentist", "call now"]
}

# 2. SCORE - High Demand / Low Competition
def score_ad(impressions, clicks, spent, conversions):
    if spent == 0 or impressions == 0:
        return 0
    ctr = clicks / impressions * 100
    cpc = spent / clicks if clicks > 0 else 999
    conv_rate = conversions / clicks * 100 if clicks > 0 else 0
    demand = ctr + conv_rate
    competition = cpc * 10
    score = demand / (competition + 1) * 100
    return round(score, 2)

# 3. FIND CATEGORY FROM AD TEXT
def find_category(text):
    text = text.lower()
    for cat, keywords in CATEGORIES.items():
        for kw in keywords:
            if kw in text:
                return cat
    return "General"

# 4. CREATE 3 NEW ADS FROM A WINNER
def create_new_ads(winner_text, category, platform):
    hooks = [
        f"Stop wasting money on {category} - try this instead",
        f"Most people get {category} wrong - here's why",
        f"I tried everything for {category} until I found this",
    ]
    hook = random.choice(hooks)
    if platform == "Facebook":
        return f"HOOK: {hook}\nSTORY: {winner_text[:80]}...\nCTA: Click Learn More to see how it works."
    if platform == "Google":
        return f"HEADLINE: Best {category} Solution | {hook}\nDESC: Proven results. No guesswork. See how it works today."
    if platform == "TikTok":
        return f"HOOK (3 sec): {hook}\nSCRIPT: POV: You finally fix {category}... Here's the 3 steps... Follow for part 2"

# 5. MAIN - PULL ALL CSVs
def run():
    winners = []
    # PULL ALL - every CSV file in this folder
    csv_files = glob.glob("*.csv")
    print(f"Found {len(csv_files)} CSV files: {csv_files}")

    for csv_file in csv_files:
        try:
            with open(csv_file, newline='', encoding='utf-8', errors='ignore') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    impressions = float(row.get("Impressions", row.get("impressions", 0)) or 0)
                    clicks = float(row.get("Clicks", row.get("clicks", 0)) or 0)
                    spent = float(row.get("Spent", row.get("spent", row.get("ad_spend_gbp", 0))) or 0)
                    conversions = float(row.get("Total_Conversion", row.get("conversions", row.get("platform_conversions", 0))) or 0)
                    text = str(row.get("Ad Topic Line", row.get("campaign", row.get("ad_topic", ""))))

                    s = score_ad(impressions, clicks, spent, conversions)
                    # PULL ALL - no filter, keep everything
                    cat = find_category(text)
                    winners.append({"score": s, "category": cat, "text": text, "source_file": csv_file})
        except Exception as e:
            print(f"Skipped {csv_file}: {e}")

    # Sort best first - ALL, no [:10] limit
    winners = sorted(winners, key=lambda x: x["score"], reverse=True)

    # Create new ads - ALL winners x ALL 3 platforms
    output = []
    for w in winners:
        for platform in ["Facebook", "Google", "TikTok"]:
            new_ad = create_new_ads(w["text"], w["category"], platform)
            output.append({
                "category": w["category"],
                "score": w["score"],
                "platform": platform,
                "original_hint": w["text"],
                "source_file": w["source_file"],
                "new_ad": new_ad
            })

    with open("new_ads.json", "w") as out:
        json.dump(output, out, indent=2)

    print(f"Done! Pulled ALL: {len(winners)} ads, created {len(output)} new ads")
    print("Check new_ads.json")

if __name__ == "__main__":
    run()
