from flask import Flask
import os

app = Flask(__name__)

STYLE = """
<style>
* { box-sizing:border-box; font-family: 'Segoe UI', Arial, sans-serif; }
body { margin:0; background:#f0f2ff; color:#1a1a2e; }
.header { background: linear-gradient(135deg,#6a11cb 0%,#2575fc 100%); color:white; padding:30px 20px; text-align:center; }
.header h1 { margin:0; font-size:36px; letter-spacing:1px; }
.header p { opacity:0.9; margin:8px 0 0; }
.wrap { max-width:900px; margin:-10px auto 30px; padding:0 20px; }
.grid { display:grid; grid-template-columns:1fr 1fr; gap:16px; margin-top:20px; }
@media(max-width:600px){ .grid{ grid-template-columns:1fr; } }
.card { background:white; padding:22px; border-radius:16px; box-shadow:0 4px 20px rgba(0,0,0,0.08); text-align:center; }
.card h3 { margin:5px 0; font-size:19px; }
.card p { color:#666; font-size:14px; }
.btn { display:block; padding:12px; border-radius:10px; text-decoration:none; font-weight:bold; margin-top:12px; }
.btn-dark { background:#1a1a2e; color:white; }
.btn-light { background:#eee; color:#888; }
.card-live { background: linear-gradient(135deg,#1a1a2e,#2d2d5a); color:white; }
.card-live p { color:#ccc; }
.card-live .btn { background:white; color:black; }
.footer { text-align:center; color:#888; font-size:13px; margin:25px 0; }
.footer a { color:#2575fc; text-decoration:none; margin:0 8px; }
.badge { display:inline-block; background:#00d084; color:white; padding:4px 12px; border-radius:20px; font-size:12px; font-weight:bold; }
</style>
"""

@app.route('/')
def home():
    return f"""
    <html><head><meta name="viewport" content="width=device-width, initial-scale=1">{STYLE}</head>
    <body>
    <div class="header"><h1>POPLUL AI 🚀</h1><p>Your AI SEO Automation Dashboard - Direct Code, More Powerful Than Zapier</p><br><span class="badge">● LIVE</span></div>
    <div class="wrap">
    <div class="grid">
      <div class="card"><div style="font-size:32px">🔍</div><h3>ML1 - Keyword Finder</h3><p>Find winning keywords before competitors</p><span class="btn btn-light">Coming Soon</span></div>
      <div class="card"><div style="font-size:32px">✍️</div><h3>ML2 - Title Generator</h3><p>Generate click-worthy titles that get clicks</p><span class="btn btn-light">Coming Soon</span></div>
      <div class="card"><div style="font-size:32px">📅</div><h3>ML3 - Content Planner</h3><p>Plan articles that rank on Google</p><span class="btn btn-light">Coming Soon</span></div>
      <div class="card"><div style="font-size:32px">✅</div><h3>ML4 - SEO Checker</h3><p>Check your page SEO in seconds</p><span class="btn btn-light">Coming Soon</span></div>
      <div class="card"><div style="font-size:32px">🕵️</div><h3>ML5 - Competitor Spy</h3><p>See what competitors rank for</p><span class="btn btn-light">Coming Soon</span></div>
      <div class="card card-live"><div style="font-size:32px">🩺</div><h3>ML6 - Console Doctor</h3><p>Diagnose your Search Console & get prescription</p><a href="/console-doctor" class="btn">OPEN ML6 →</a></div>
    </div>
    <div class="footer"><a href="/privacy">Privacy Policy</a> | <a href="/terms">Terms of Service</a> | <a href="/health">Health</a><br><br>Poplul AI - Built with Direct Code</div>
    </div></body></html>
    """

@app.route('/health')
def health():
    return "OK"

@app.route('/privacy')
def privacy():
    return f"<html><head>{STYLE}</head><body><div class='wrap' style='background:white;padding:30px;border-radius:16px;margin-top:20px'><h1>Privacy Policy - Poplul AI</h1><p><b>Last Updated: December 13, 2026</b></p><p>Poplul AI respects your privacy. When you use Console Doctor, you paste keyword data into your browser. This data is processed in your browser only and is NOT stored on our servers.</p><p>We do not collect passwords or Search Console login credentials.</p><p><a href='/'>← Back to Dashboard</a></p></div></body></html>"

@app.route('/terms')
def terms():
    return f"<html><head>{STYLE}</head><body><div class='wrap' style='background:white;padding:30px;border-radius:16px;margin-top:20px'><h1>Terms of Service - Poplul AI</h1><p><b>Last Updated: December 13, 2026</b></p><p>Poplul AI provides AI SEO tools for keyword analysis. Results are suggestions, not guarantees of ranking.</p><p>You agree to use Poplul AI for lawful SEO purposes only.</p><p><a href='/'>← Back to Dashboard</a></p></div></body></html>"

@app.route("/console-doctor")
def console_doctor():
    return f"""
    <html><head><meta name="viewport" content="width=device-width, initial-scale=1">{STYLE}</head>
    <body>
    <div class="header"><h1>ML6 - Console Doctor 🩺</h1><p>Paste your Search Console data, get a prescription</p></div>
    <div class="wrap" style="background:white;padding:25px;border-radius:16px;margin-top:20px;box-shadow:0 4px 20px rgba(0,0,0,0.08)">
    <p><b>Format:</b> keyword, impressions, clicks, position</p>
    <p style="color:#666">Example: handmade soap, 5000, 10, 8.2</p>
    <textarea id="data" rows="8" style="width:100%;padding:12px;border-radius:10px;border:1px solid #ddd">handmade soap, 5000, 10, 8.2
jamaican black soap, 2000, 150, 3.5
natural soap for dry skin, 800, 5, 9.1
vegan soap gift set, 300, 0, 12.0</textarea><br><br>
    <button onclick="analyze()" style="padding:14px 20px;background:linear-gradient(135deg,#6a11cb,#2575fc);color:white;border:none;border-radius:10px;font-weight:bold;width:100%;font-size:16px">✨ Analyze My Console</button>
    <pre id="out" style="white-space:pre-wrap;background:#f0f2ff;padding:15px;border-radius:10px;margin-top:15px"></pre>
    <script>
    function analyze(){{
      let lines=document.getElementById('data').value.split('\\n');
      let out="=== POPLUL AI PRESCRIPTION ===\\n\\n";
      lines.forEach(l=>{{
        let p=l.split(',');
        if(p.length<4) return;
        let kw=p[0].trim(), imp=parseFloat(p[1]), clicks=parseFloat(p[2]), pos=parseFloat(p[3]);
        let ctr=imp>0 ? ((clicks/imp)*100).toFixed(2) : 0;
        out+=`Keyword: ${{kw}}\\nImpressions: ${{imp}} | Clicks: ${{clicks}} | CTR: ${{ctr}}% | Position: ${{pos}}\\n`;
        if(imp>1000 && clicks<20){{ out+=`DIAGNOSIS: High Impressions, No Clicks - TITLE PROBLEM\\nPRESCRIPTION: Change to: 'Best ${{kw}} - [Add Number + Benefit]' + Add meta description.\\n\\n`; }}
        else if(pos>=4 && pos<=10){{ out+=`DIAGNOSIS: EASY WIN - Page 1, Bottom (Position ${{pos}})\\nPRESCRIPTION: Write: '10 Best ${{kw}} in 2026' + Add internal link + FAQ. Top 3 in 7 days.\\n\\n`; }}
        else if(pos>10){{ out+=`DIAGNOSIS: Page 2+ - Need New Article\\nPRESCRIPTION: Write new article targeting '${{kw}}' - 800 words.\\n\\n`; }}
        else {{ out+=`DIAGNOSIS: WINNING - Top 3!\\nPRESCRIPTION: Keep it. Add more content to stay #1.\\n\\n`; }}
      }});
      out+="\\n=== NEW ARTICLE PLAN ===\\nPick the EASY WIN keyword. Write: Title, Intro, 5 Benefits, FAQ, Call to Action.";
      document.getElementById('out').innerText=out;
    }}
    </script>
    <p><a href="/">← Back to Dashboard</a></p></div></body></html>
    """

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)
