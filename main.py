from flask import Flask, request, jsonify, render_template_string
import json, os, glob
from datetime import datetime

app = Flask(__name__)
HISTORY_FILE = "history.json"

# --- SEO TRAINING DATA LOADER ---
def load_training_data():
    all_data = []
    for file in sorted(glob.glob("training_data_*.json")):
        try:
            with open(file, 'r') as f:
                data = json.load(f)
                if isinstance(data, list):
                    all_data.extend(data)
        except:
            pass
    return all_data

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
<div class="header"><h1>🌐 Poplul AI Dashboard</h1><p>SEO Intelligence Suite • Full History + Undo 🧠</p><span style="background:#dcfce7;color:#166534;padding:6px 14px;border-radius:20px">● LIVE</span></div>
<div class="grid">
<div class="card"><h3>🔍 ML1 Keyword Finder</h3><p>Coming Soon</p></div>
<div class="card"><h3>✍️ ML2 Title Generator</h3><p>Coming Soon</p></div>
<div class="card"><h3>📅 ML3 Content Planner</h3><p>Coming Soon</p></div>
<div class="card"><h3>✅ ML4 SEO Checker</h3><p>Coming Soon</p></div>
<div class="card"><h3>🕵️ ML5 Competitor Spy</h3><p>Coming Soon</p></div>
<div class="card dark"><h3>🩺 ML6 Console Doctor</h3><p>Paste Search Console data. I remember EVERY check.</p>
<textarea id="data">Query, Impressions, Clicks, Position
yahoo rank checker, 66, 0, 38.3
yahoo ranking checker, 59, 0, 39.0
yahoo ranking check, 25, 0, 41.6
yahoo keyword ranking, 19, 0, 39.5
yahoo keyword rank checker, 17, 0, 39.6
yahoo rank tracker, 13, 0, 34.8
walmart checker, 12, 1, 12.5</textarea><br><br>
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
    return render_template_string(DASH)

@app.route("/analyze", methods=["POST"])
def analyze():
    raw = request.json.get("data","")
    history = load_history()
    html=""
    rows = []  # for summary
    for line in raw.strip().split("\n"):
        if not line.strip(): continue
        parts=[x.strip() for x in line.split(",")]
        if len(parts) < 2: continue
        kw = parts[0]
        # FIX 1: Skip header row
        if kw.lower() in ("query", "keyword", "queries"):
            continue
        if kw.lower().startswith("query,"):
            continue
        imp = int(safe_num(parts[1] if len(parts)>1 else 0, 0))
        clicks = int(safe_num(parts[2] if len(parts)>2 else 0, 0))
        pos = safe_num(parts[3] if len(parts)>3 else 29.5, 29.5)
        warn = ""
        if len(parts) < 4 or "?" in line:
            warn = "<br><small style='color:orange'>⚠️ Position was ? - used 29.5.</small>"
        # FIX 2: Correct logic order - check 0 impressions FIRST
        if imp == 0:
            diag="No Data - Ignore"; pres=f"Google showed '{kw}' 0 times. Skip this row."
        elif imp > 50 and clicks == 0 and pos > 20:
            diag="Not Ranking - Too Far Down"; pres=f"Add '{kw}' to H1, add 500 words, add 2 internal links."
        elif pos > 30:
            diag="Not Ranking - Too Far Down"; pres=f"Add '{kw}' to H1, add 500 words, add 2 internal links."
        elif pos > 10 and clicks == 0:
            diag="Page 2 - Close"; pres=f"Add '{kw}' to Title, add FAQ to push to Page 1."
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
    # FIX 3: Overall Recommendation Summary - like ChatGPT
    total_imp = sum(r["imp"] for r in rows)
    total_clicks = sum(r["clicks"] for r in rows)
    # Primary = highest impressions
    rows_sorted = sorted(rows, key=lambda x: x["imp"], reverse=True)
    primary = rows_sorted[0]["kw"] if rows_sorted else ""
    secondaries = ", ".join([r["kw"] for r in rows_sorted[1:4]]) if len(rows_sorted) > 1 else ""
    # Quick win = closest to Page 1 (lowest position > 10)
    page2 = [r for r in rows if r["pos"] > 10]
    quick_win = min(page2, key=lambda x: x["pos"])["kw"] if page2 else primary
    quick_win_pos = min(page2, key=lambda x: x["pos"])["pos"] if page2 else ""
    summary = f"""<div class='summary'><b>📊 OVERALL RECOMMENDATION</b><br>
    <b>Primary Keyword:</b> {primary}<br>
    <b>Secondary Keywords:</b> {secondaries}<br>
    <b>Biggest Opportunity:</b> Turn {total_imp} impressions into clicks (currently {total_clicks} clicks)<br>
    <b>Quick Win:</b> Fix '{quick_win}' first - Position {quick_win_pos}, closest to Page 1</div>"""
    html = summary + html
    save_history(history)
    return jsonify({"html":html})

@app.route("/undo", methods=["POST"])
def undo():
    kw = request.json.get("keyword","")
    history = load_history()
    if kw in history and history[kw]:
        if isinstance(history[kw], dict):
            history[kw]=[history[kw]]
        removed = history[kw].pop()
        save_history(history)
        return jsonify({"message": f"Undone! Removed Pos {removed['position']} from {removed['date']}."})
    return jsonify({"message": "Nothing to undo."})
# --- SEO AI PREDICT ---
@app.route("/api/seo_predict", methods=["POST"])
def seo_predict():
    data = request.get_json(force=True)
    match = find_similar_case(data)
    if not match:
        return jsonify({"error": "No training data loaded", "loaded": len(TRAINING_DATA)})
    return jsonify({
        "loaded_scenarios": len(TRAINING_DATA),
        "matched_keyword": match.get("keyword"),
        "diagnosis": match.get("diagnosis"),
        "prescription": match.get("prescription"),
        "matched_case": match
    })

@app.route("/api/training_count")
def training_count():
    return jsonify({"loaded_scenarios": len(TRAINING_DATA)})
# --- ML4 SEO CHECKER ---
@app.route("/ml4", methods=["GET", "POST"])
def ml4():
    result = None
    if request.method == "POST":
        try:
            new_page = {
                "title_ok": request.form.get("title_ok", "No"),
                "meta_description_ok": request.form.get("meta_description_ok", "No"),
                "h1_count": int(request.form.get("h1_count", 1)),
                "mobile_ok": request.form.get("mobile_ok", "Yes"),
                "bounce_rate": float(request.form.get("bounce_rate", 70)),
                "page_speed_sec": float(request.form.get("page_speed_sec", 3.0)),
            }
            match = find_similar_case(new_page)
            if match:
                result = {"diagnosis": match.get("diagnosis"), "prescription": match.get("prescription"), "matched_keyword": match.get("keyword")}
        except Exception as e:
            result = {"diagnosis": f"Error: {e}", "prescription": "Check your numbers and try again", "matched_keyword": ""}
    return f"""
    <html><head><meta name="viewport" content="width=device-width, initial-scale=1">
    <style>body{{font-family:Arial;padding:20px;max-width:600px;margin:auto}}input,select{{width:100%;padding:10px;margin:8px 0}}button{{background:#7c3aed;color:white;padding:12px;width:100%;border:none;border-radius:8px;font-size:16px}}.box{{background:#f3f0ff;padding:15px;border-radius:10px;margin-top:15px}}</style></head>
    <body><h2>ML4 - SEO Checker</h2><p>Trained on {len(TRAINING_DATA)} scenarios</p>
    <form method="POST">
    Title OK? <select name="title_ok"><option>Yes</option><option>No</option></select>
    Meta Description OK? <select name="meta_description_ok"><option>Yes</option><option>No</option></select>
    H1 Count <input name="h1_count" type="number" value="1">
    Mobile OK? <select name="mobile_ok"><option>Yes</option><option>No</option></select>
    Bounce Rate % <input name="bounce_rate" type="number" value="70">
    Page Speed (sec) <input name="page_speed_sec" type="number" step="0.1" value="3.0">
    <button type="submit">Check SEO</button></form>
    {f'<div class="box"><b>Matched:</b> {result["matched_keyword"]}<br><br><b>Diagnosis:</b><br>{result["diagnosis"]}<br><br><b>Prescription:</b><br>{result["prescription"]}</div>' if result else ''}
    <br><a href="/">Back to Home</a></body></html>
    """
if __name__=="__main__":
    app.run(host="0.0.0.0", port=10000)
