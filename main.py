from flask import Flask, request, jsonify, render_template_string
import json, os
from datetime import datetime

app = Flask(__name__)
HISTORY_FILE = "history.json"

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
    # FIX: Handles ? , blank, or text - never crashes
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
input.undo-input { width:100%; padding:12px; border-radius:10px; border:1px solid #ddd; margin-top:10px; color:#111; }
textarea { width:100%; height:140px; padding:12px; border-radius:10px; border:1px solid #ddd; }
.result { background:#f8fafc; padding:12px; border-radius:10px; margin-top:10px; border-left:4px solid #2563eb; color:#111; }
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
<div class="card dark"><h3>🩺 ML6 Console Doctor</h3><p>Paste Search Console data. I remember EVERY check. ? is OK now - I will fix it.</p>
<textarea id="data">rank finder, 125, 0, 38
easy rank, 19, 1, 32</textarea><br><br>
<button type="button" id="analyzeBtn">✨ Analyze My Console</button>
<button type="button" class="undo-toggle" id="undoToggleBtn">↩️ Undo ▼ (Open / Close)</button>
<div id="undoBox">
<input class="undo-input" id="undoKw" placeholder="Type keyword to undo, e.g. rank finder">
<button type="button" class="undo-do" id="undoDoBtn">↩️ Confirm Undo Last Check</button>
</div>
<div id="out"></div></div>
</div>
<script>
document.getElementById('undoToggleBtn').addEventListener('click', function(){
 let box=document.getElementById('undoBox');
 box.style.display = (box.style.display==='block') ? 'none' : 'block';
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
  out.innerHTML=j.html || '<div class="result">No results - check format: keyword, impressions, clicks, position</div>';
 }catch(e){
  out.innerHTML='<div class="result">ERROR: '+e.message+' - Refresh and try again in 30 sec.</div>';
 }
 btn.textContent='✨ Analyze My Console';
});
document.getElementById('undoDoBtn').addEventListener('click', async function(){
 let kw=document.getElementById('undoKw').value.trim();
 if(!kw){ alert('Type the keyword first, e.g. rank finder'); return; }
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
    for line in raw.strip().split("\n"):
        if not line.strip(): continue
        parts=[x.strip() for x in line.split(",")]
        if len(parts) < 2: continue
        kw = parts[0]
        # FIX: ? will not break it anymore - uses defaults
        imp = int(safe_num(parts[1] if len(parts)>1 else 0, 0))
        clicks = int(safe_num(parts[2] if len(parts)>2 else 0, 0))
        pos = safe_num(parts[3] if len(parts)>3 else 29.5, 29.5)
        warn = ""
        if len(parts) < 4 or "?" in line:
            warn = "<br><small style='color:orange'>⚠️ Position was ? - used 29.5. Update it with real Position from Search Console next time.</small>"
        if imp>100 and clicks==0:
            diag="Page 2+ - Need New Article"; pres=f"Write new article targeting '{kw}' - 800 words."
        elif pos>30:
            diag="Not Ranking - Too Far Down"; pres=f"Add '{kw}' to H1, add 500 words, add 2 internal links."
        else:
            diag="Good - Keep Optimizing"; pres=f"Keep '{kw}' - add FAQ to push to Top 3."
        if kw not in history:
            history[kw]=[]
        # FIX: old history was dict, new is list - convert it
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
        html="<div class='result'>No valid lines. Use format: keyword, impressions, clicks, position<br>Example: rank finder, 125, 0, 38</div>"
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
        return jsonify({"message": f"Undone! Removed Pos {removed['position']} from {removed['date']}. Your real history is back."})
    return jsonify({"message": "Nothing to undo."})

if __name__=="__main__":
    app.run(host="0.0.0.0", port=10000)
