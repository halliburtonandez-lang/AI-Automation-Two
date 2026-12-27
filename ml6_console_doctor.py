# main.py - FIXED FULL REPLACEMENT
# Works together with ml6_console_doctor.py (FIXED version)
# FIXES: No 29.5 fallback. ? / blank / - = None = N/A. Header names win. Safe history save.

import json
import os
from datetime import datetime

try:
    from flask import Flask, request, render_template_string, jsonify
except ImportError:
    raise SystemExit("Flask not installed. Run: pip install flask")

# --- ML6 Brain ---
ML6_ENABLED = False
ml6 = None
try:
    from ml6_console_doctor import ConsoleDoctor
    ml6 = ConsoleDoctor()
    ML6_ENABLED = True
    print("ML6 loaded OK")
except Exception as e:
    print(f"ML6 not loaded: {e}")
    ML6_ENABLED = False

app = Flask(__name__)

HISTORY_FILE = "history.json"

# ---------- Helpers - THE FIX LIVES HERE ----------

def _pos_or_none(v):
    """? / blank / - / N/A / None -> None. Never 0, never 29.5."""
    if v is None:
        return None
    s = str(v).strip()
    if s == "" or s == "-" or s == "?" or s.lower() in ("n/a", "none", "nan"):
        return None
    try:
        return float(s.replace(",", "."))
    except Exception:
        return None

def _to_int(v):
    if v is None:
        return 0
    s = str(v).strip()
    if s == "" or s == "-" or s == "?":
        return 0
    try:
        return int(float(s))
    except Exception:
        return 0

def _split_line(line):
    # Supports comma, semicolon, pipe, tab
    for sep in ["\t", "|", ";"]:
        if sep in line:
            return [p.strip() for p in line.split(sep)]
    return [p.strip() for p in line.split(",")]

def parse_pasted_data(raw_text):
    """
    Returns list of dicts: {query, impressions, clicks, position, position_display}
    Header names win. No header = GSC order: Query, Clicks, Impressions, CTR, Position
    App order with header: Query, Impressions, Clicks, Position also works.
    """
    rows = []
    if not raw_text or not str(raw_text).strip():
        return rows
    lines = [l.strip() for l in str(raw_text).strip().split("\n") if l.strip()]
    if not lines:
        return rows

    # Default = GSC no-header: Query=0, Clicks=1, Impressions=2, Position=4
    idx_kw, idx_imp, idx_clicks, idx_pos = 0, 2, 1, 4
    start = 0

    first = [p.strip().lower() for p in _split_line(lines[0])]
    is_header = any("query" in p or "keyword" in p for p in first) or "impressions" in first or "position" in first
    if is_header:
        for i, c in enumerate(first):
            if "query" in c or "keyword" in c:
                idx_kw = i
            elif "impression" in c:
                idx_imp = i
            elif "click" in c:
                idx_clicks = i
            elif "position" in c:
                idx_pos = i
        start = 1

    for line in lines[start:]:
        parts = _split_line(line)
        if len(parts) <= max(idx_kw, idx_imp, idx_clicks, idx_pos):
            continue
        kw = parts[idx_kw]
        if not kw:
            continue
        imp = _to_int(parts[idx_imp])
        clk = _to_int(parts[idx_clicks])
        pos = _pos_or_none(parts[idx_pos])
        rows.append({
            "query": kw,
            "impressions": imp,
            "clicks": clk,
            "position": pos,
            "position_display": f"{pos:.1f}" if pos is not None else "N/A",
        })
    return rows

def load_history():
    try:
        if os.path.exists(HISTORY_FILE):
            with open(HISTORY_FILE, encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
    except Exception:
        pass
    return []

def save_history_safe(new_items):
    # History must NEVER crash analysis
    try:
        hist = load_history()
        hist.extend(new_items)
        # Keep last 500 only
        hist = hist[-500:]
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(hist, f, indent=2)
    except Exception as e:
        print(f"History save skipped: {e}")

def analyze_rows(rows):
    """Calls ML6. If ML6 missing, uses same logic locally so it never dies."""
    out = []
    for r in rows:
        if ML6_ENABLED and ml6 is not None:
            d = ml6.diagnose(r["query"], r["impressions"], r["clicks"], r["position"])
        else:
            # Fallback - same rules, no ML6 file needed
            pos = r["position"]
            imp = r["impressions"]
            clk = r["clicks"]
            ctr = (clk / imp * 100) if imp > 0 else 0
            if pos is None:
                d = {"query": r["query"], "impressions": imp, "clicks": clk,
                     "position": None, "position_display": "N/A",
                     "ctr_percent": round(ctr, 2), "ctr": round(ctr, 2),
                     "opportunity": "No Position Data",
                     "action": f"Check '{r['query']}' in Search Console - position is missing.",
                     "optimism": "Cannot diagnose without position",
                     "diagnosis": "No Position Data"}
            elif pos <= 3:
                d = {"query": r["query"], "impressions": imp, "clicks": clk,
                     "position": pos, "position_display": f"{pos:.1f}",
                     "ctr_percent": round(ctr, 2), "ctr": round(ctr, 2),
                     "opportunity": "PROTECT", "action": "Protect Top 3 - Keep title, add 1 FAQ + 1 internal link.",
                     "optimism": "OPTIMISTIC - Already winning", "diagnosis": "PROTECT - OPTIMISTIC"}
            elif pos <= 10:
                d = {"query": r["query"], "impressions": imp, "clicks": clk,
                     "position": pos, "position_display": f"{pos:.1f}",
                     "ctr_percent": round(ctr, 2), "ctr": round(ctr, 2),
                     "opportunity": "PROTECT", "action": "Protect Top 10 - Improve CTR + Add FAQ + Internal Link",
                     "optimism": "OPTIMISTIC - Already winning", "diagnosis": "PROTECT - OPTIMISTIC"}
            elif pos <= 20:
                d = {"query": r["query"], "impressions": imp, "clicks": clk,
                     "position": pos, "position_display": f"{pos:.1f}",
                     "ctr_percent": round(ctr, 2), "ctr": round(ctr, 2),
                     "opportunity": "HIGH", "action": "Fix Title + H1 - will jump to Top 10",
                     "optimism": "OPTIMISTIC - Quick win, 7 days", "diagnosis": "HIGH - OPTIMISTIC"}
            elif pos <= 30:
                d = {"query": r["query"], "impressions": imp, "clicks": clk,
                     "position": pos, "position_display": f"{pos:.1f}",
                     "ctr_percent": round(ctr, 2), "ctr": round(ctr, 2),
                     "opportunity": "MEDIUM", "action": "Add FAQ + Schema + Fix Meta",
                     "optimism": "MODERATE - Needs work", "diagnosis": "MEDIUM - MODERATE"}
            else:
                d = {"query": r["query"], "impressions": imp, "clicks": clk,
                     "position": pos, "position_display": f"{pos:.1f}",
                     "ctr_percent": round(ctr, 2), "ctr": round(ctr, 2),
                     "opportunity": "LOW", "action": "Rewrite Page - Too far to tweak",
                     "optimism": "LOW - Rewrite needed", "diagnosis": "LOW - LOW"}
        # Always use position_display from ML6 / fallback - never raw 0
        if "position_display" not in d:
            d["position_display"] = f"{d['position']:.1f}" if d.get("position") is not None else "N/A"
        if "ctr_percent" not in d and "ctr" in d:
            d["ctr_percent"] = d["ctr"]
        d["checked_at"] = datetime.now().isoformat(timespec="seconds")
        out.append(d)
    return out

# ---------- HTML ----------

PAGE = """
<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ML6 Console Doctor</title>
<style>
body{font-family:system-ui,Arial,sans-serif;max-width:900px;margin:0 auto;padding:16px;background:#0f172a;color:#e2e8f0}
h1{font-size:22px} .card{background:#1e293b;padding:16px;border-radius:12px;margin:12px 0}
textarea{width:100%;min-height:160px;border-radius:8px;padding:10px;font-size:14px}
button{background:#22c55e;color:#000;border:0;padding:12px 20px;border-radius:8px;font-weight:700;cursor:pointer;width:100%}
.badge{display:inline-block;padding:4px 10px;border-radius:20px;font-size:12px;font-weight:700}
.HIGH{background:#22c55e;color:#000}.PROTECT{background:#3b82f6;color:#fff}.MEDIUM{background:#f59e0b;color:#000}.LOW{background:#ef4444;color:#fff}
table{width:100%;border-collapse:collapse;font-size:14px} td,th{padding:8px;border-bottom:1px solid #334155;text-align:left}
small{color:#94a3b8}
</style></head><body>
<h1>🩺 ML6 Console Doctor</h1>
<p><small>ML6: {{ "LOADED" if ml6_enabled else "NOT LOADED - using fallback" }} | Paste GSC data. Header names win. No header = GSC order: Query, Clicks, Impressions, Position. ? = N/A.</small></p>
<div class="card">
<form method="post" action="/analyze">
<label><b>Paste Search Console data:</b></label><br>
<textarea name="data" placeholder="Query,Clicks,Impressions,Position&#10;emergency plumber kingston,2,279,19.8&#10;ocho rios beach,200,5400,5.2&#10;test keyword,5,100,?"></textarea><br><br>
<button type="submit">Analyze</button>
</form>
</div>
{% if results %}
<div class="card"><h3>Results ({{ results|length }})</h3>
<table><tr><th>Query</th><th>Imp</th><th>Clicks</th><th>Pos</th><th>CTR</th><th>Diagnosis</th><th>Prescription</th></tr>
{% for d in results %}
<tr><td><b>{{ d.query }}</b></td><td>{{ d.impressions }}</td><td>{{ d.clicks }}</td><td>{{ d.position_display }}</td><td>{{ d.get('ctr_percent', d.get('ctr', 0)) }}%</td>
<td><span class="badge {{ d.opportunity }}">{{ d.opportunity }}</span><br><small>{{ d.get('diagnosis','') }}</small></td>
<td>{{ d.action }}<br><small>{{ d.get('optimism','') }}</small></td></tr>
{% endfor %}</table></div>
{% endif %}
<div class="card"><small>Test: emergency plumber kingston,2,279,19.8 should be HIGH. test keyword,5,100,? should be N/A / No Position Data - never 0, never 29.5.</small></div>
</body></html>
"""

@app.route("/", methods=["GET"])
def home():
    return render_template_string(PAGE, results=None, ml6_enabled=ML6_ENABLED)

@app.route("/analyze", methods=["POST"])
def analyze():
    raw = request.form.get("data", "") or ""
    rows = parse_pasted_data(raw)
    results = analyze_rows(rows)
    if results:
        save_history_safe(results)
    return render_template_string(PAGE, results=results, ml6_enabled=ML6_ENABLED)

@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    data = request.get_json(silent=True) or {}
    raw = data.get("data", "") or data.get("csv_text", "") or ""
    rows = parse_pasted_data(raw)
    results = analyze_rows(rows)
    if results:
        save_history_safe(results)
    return jsonify({"ml6_enabled": ML6_ENABLED, "count": len(results), "results": results})

@app.route("/history", methods=["GET"])
def history():
    return jsonify(load_history())

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "ml6_enabled": ML6_ENABLED})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
