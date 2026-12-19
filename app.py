from flask import Flask, render_template_string, request, jsonify
import csv, glob, os

app = Flask(__name__)

TEMPLATE = """
<!DOCTYPE html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Gap Finder Dashboard</title>
<script src="https://cdn.tailwindcss.com"></script>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap" rel="stylesheet">
<style>body{font-family:'Inter',sans-serif} .card{transition:0.2s} .card:hover{transform:translateY(-2px)}</style>
</head>
<body class="bg-[#0B1220] text-white min-h-screen">
<div class="max-w-7xl mx-auto px-4 py-6">
  <div class="flex justify-between items-center">
    <div><h1 class="text-2xl font-extrabold">🚀 Ultimate Gap Finder</h1><p class="text-slate-400 text-sm">Pay-Per-Call • Money Score Dashboard • {{ fname }}</p></div>
    <div class="bg-green-500 text-black px-4 py-2 rounded-full font-bold text-sm">● LIVE • {{ total }} GAPS</div>
  </div>

  <div class="grid grid-cols-2 md:grid-cols-4 gap-4 mt-6">
    <div class="card bg-slate-800 rounded-2xl p-5"><p class="text-slate-400 text-xs">TOTAL GAPS</p><p class="text-3xl font-extrabold mt-1">{{ total }}</p><p class="text-green-400 text-xs mt-1">▲ Ready to build</p></div>
    <div class="card bg-slate-800 rounded-2xl p-5"><p class="text-slate-400 text-xs">EST. MONTHLY REVENUE</p><p class="text-3xl font-extrabold mt-1 text-green-400">${{ revenue }}</p><p class="text-slate-400 text-xs mt-1">If ranked #1-3</p></div>
    <div class="card bg-slate-800 rounded-2xl p-5"><p class="text-slate-400 text-xs">TOTAL SEARCHES / MO</p><p class="text-3xl font-extrabold mt-1">{{ volume }}</p><p class="text-slate-400 text-xs mt-1">Buyer searches</p></div>
    <div class="card bg-slate-800 rounded-2xl p-5"><p class="text-slate-400 text-xs">RISING 🔥</p><p class="text-3xl font-extrabold mt-1 text-yellow-400">{{ rising }}</p><p class="text-slate-400 text-xs mt-1">Build these FIRST</p></div>
  </div>

  <form method="get" class="flex flex-col md:flex-row gap-3 mt-6">
    <input name="q" value="{{ q }}" placeholder="🔍 Search keyword, city... e.g. miami, roofing" class="flex-1 bg-slate-800 rounded-xl px-4 py-3 outline-none placeholder:text-slate-500">
    <select name="intent" class="bg-slate-800 rounded-xl px-4 py-3">
      <option value="">All Intents</option>
      <option value="TRANSACTIONAL" {% if intent=='TRANSACTIONAL' %}selected{% endif %}>TRANSACTIONAL - Ready to Call</option>
      <option value="COMMERCIAL" {% if intent=='COMMERCIAL' %}selected{% endif %}>COMMERCIAL</option>
      <option value="RISING" {% if intent=='RISING' %}selected{% endif %}>RISING Only 🔥</option>
    </select>
    <button class="bg-white text-black font-bold px-6 py-3 rounded-xl">Filter</button>
  </form>

  <div class="mt-6 bg-slate-800 rounded-2xl overflow-hidden">
    <div class="px-5 py-4 flex justify-between"><h2 class="font-bold">Top Gaps • Sorted by Money Score</h2><span class="text-slate-400 text-sm">Top 100</span></div>
    <div class="overflow-x-auto"><table class="w-full text-sm">
      <thead class="bg-black/30 text-slate-400 text-left"><tr><th class="px-5 py-3">#</th><th class="px-5 py-3">Keyword</th><th class="px-5 py-3">Volume</th><th class="px-5 py-3">CPC</th><th class="px-5 py-3">Money</th><th class="px-5 py-3">Trend</th><th class="px-5 py-3">Intent</th><th class="px-5 py-3">Action</th></tr></thead>
      <tbody>
      {% for r in rows %}
      <tr class="border-t border-slate-700 hover:bg-slate-700/50">
        <td class="px-5 py-3 text-slate-400">{{ loop.index }}</td>
        <td class="px-5 py-3"><div class="font-bold {% if loop.index <=3 %}text-yellow-400{% endif %}">{{ r.keyword }}</div><div class="text-xs text-slate-400">{{ r.category }}</div></td>
        <td class="px-5 py-3">{{ r.volume }}</td>
        <td class="px-5 py-3">${{ r.cpc }}</td>
        <td class="px-5 py-3 font-bold text-yellow-400">${{ r.money_score }}</td>
        <td class="px-5 py-3">{% if r.trend=='RISING' %}<span class="bg-green-500/20 text-green-400 px-2 py-1 rounded-full text-xs font-bold">▲ RISING</span>{% elif r.trend=='FALLING' %}<span class="bg-red-500/20 text-red-400 px-2 py-1 rounded-full text-xs">▼ FALLING</span>{% else %}<span class="bg-slate-700 px-2 py-1 rounded-full text-xs">STABLE</span>{% endif %}</td>
        <td class="px-5 py-3"><span class="text-xs px-2 py-1 rounded-full {% if r.intent=='TRANSACTIONAL' %}bg-red-500/20 text-red-300{% else %}bg-blue-500/20 text-blue-300{% endif %}">{{ r.intent }}</span></td>
        <td class="px-5 py-3"><a href="https://www.google.com/search?q={{ r.keyword }}" target="_blank" class="bg-white text-black px-3 py-1.5 rounded-lg font-bold text-xs">Check Google ↗</a></td>
      </tr>
      {% endfor %}
      {% if not rows %}<tr><td colspan="8" class="px-5 py-10 text-center text-slate-400">No CSV found. Run ultimate_gap_finder_v3.py first, or upload a CSV in this folder.</td></tr>{% endif %}
      </tbody>
    </table></div>
  </div>
  <p class="text-center text-slate-500 text-xs mt-6">Ultimate Gap Finder V3 • Built for Pay-Per-Call • Data: DataForSEO + Google SERP</p>
</div></body></html>
"""

def load_rows():
    files = glob.glob("V3_SMART_GAPS_*.csv") + glob.glob("*.csv")
    # Prefer V3 file
    v3 = glob.glob("V3_SMART_GAPS_*.csv")
    if v3:
        fname = max(v3, key=os.path.getctime)
    elif files:
        fname = max(files, key=os.path.getctime)
    else:
        return [], "No CSV yet"
    rows = []
    try:
        with open(fname, encoding="utf-8", errors="ignore") as f:
            rows = list(csv.DictReader(f))
    except:
        rows = []
    return rows, os.path.basename(fname)

@app.route("/")
def home():
    rows, fname = load_rows()
    q = request.args.get("q","").lower()
    intent = request.args.get("intent","")
    filtered = rows
    if q:
        filtered = [r for r in filtered if q in (r.get("keyword","").lower())]
    if intent == "TRANSACTIONAL":
        filtered = [r for r in filtered if r.get("intent")=="TRANSACTIONAL"]
    elif intent == "COMMERCIAL":
        filtered = [r for r in filtered if r.get("intent")=="COMMERCIAL"]
    elif intent == "RISING":
        filtered = [r for r in filtered if r.get("trend")=="RISING"]
    filtered = sorted(filtered, key=lambda x: float(x.get("money_score",0) or 0), reverse=True)[:100]
    total = len(rows)
    revenue = sum(float(r.get("estimated_revenue",0) or 0) for r in rows)
    volume = sum(int(float(r.get("volume",0) or 0)) for r in rows)
    rising = sum(1 for r in rows if r.get("trend")=="RISING")
    return render_template_string(TEMPLATE, rows=filtered, total=total, revenue=f"{revenue:,.0f}", volume=f"{volume:,}", rising=rising, fname=fname, q=request.args.get("q",""), intent=intent)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
"""

**3. Scroll down -> Commit changes**

**Step 3 - Update requirements.txt**

1. Open `requirements.txt`
2. Pencil ✏️ -> Make it:
