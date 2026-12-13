from flask import Flask
import os

app = Flask(__name__)

# --- DASHBOARD HOME ---
@app.route('/')
def home():
    return """
    <html><body style="font-family:Arial;padding:20px;max-width:800px;margin:auto;background:#f9f9f9">
    <h1 style="text-align:center">POPLUL AI 🚀</h1>
    <p style="text-align:center">Your AI SEO Automation Dashboard - Direct Code, No Middleman</p>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:15px;margin-top:20px">
      <div style="background:white;padding:20px;border-radius:10px;text-align:center"><h3>ML1 - Keyword Finder</h3><p>Find winning keywords</p><button style="padding:10px;background:#eee;border:none;width:100%">Coming Soon</button></div>
      <div style="background:white;padding:20px;border-radius:10px;text-align:center"><h3>ML2 - Title Generator</h3><p>Generate click-worthy titles</p><button style="padding:10px;background:#eee;border:none;width:100%">Coming Soon</button></div>
      <div style="background:white;padding:20px;border-radius:10px;text-align:center"><h3>ML3 - Content Planner</h3><p>Plan articles that rank</p><button style="padding:10px;background:#eee;border:none;width:100%">Coming Soon</button></div>
      <div style="background:white;padding:20px;border-radius:10px;text-align:center"><h3>ML4 - SEO Checker</h3><p>Check your page SEO</p><button style="padding:10px;background:#eee;border:none;width:100%">Coming Soon</button></div>
      <div style="background:white;padding:20px;border-radius:10px;text-align:center"><h3>ML5 - Competitor Spy</h3><p>See what competitors rank for</p><button style="padding:10px;background:#eee;border:none;width:100%">Coming Soon</button></div>
      <div style="background:#000;color:white;padding:20px;border-radius:10px;text-align:center"><h3>ML6 - Console Doctor 🩺</h3><p>Diagnose your Search Console</p><a href="/console-doctor" style="display:block;padding:10px;background:white;color:black;text-decoration:none;font-weight:bold">OPEN ML6 →</a></div>
    </div>
    <p style="text-align:center;margin-top:30px"><a href="/privacy">Privacy Policy</a> | <a href="/terms">Terms of Service</a> | <a href="/health">Health</a></p>
    <p style="text-align:center;color:#888;font-size:12px">Poplul AI - Built with Direct Code, More Powerful Than Zapier</p>
    </body></html>
    """

@app.route('/health')
def health():
    return "OK"

# --- PRIVACY POLICY ---
@app.route('/privacy')
def privacy():
    return """
    <html><body style="font-family:Arial;padding:20px;max-width:800px;margin:auto">
    <h1>Privacy Policy - Poplul AI</h1>
    <p><b>Last Updated: December 13, 2026</b></p>
    <p>Poplul AI respects your privacy. This policy explains what we collect.</p>
    <h3>1. What We Collect</h3>
    <p>When you use Console Doctor, you paste keyword data (keyword, impressions, clicks, position) into your browser. This data is processed in your browser only and is NOT stored on our servers.</p>
    <h3>2. What We Do NOT Collect</h3>
    <p>We do not collect passwords, personal emails, or Search Console login credentials. Never enter passwords into Poplul AI.</p>
    <h3>3. Cookies & Analytics</h3>
    <p>We do not use tracking cookies for advertising. Basic server logs (Render) may store IP and visit time for security.</p>
    <h3>4. Contact</h3>
    <p>Questions? Contact us via Poplul AI dashboard.</p>
    <p><a href="/">Back to Dashboard</a></p>
    </body></html>
    """

# --- TERMS OF SERVICE ---
@app.route('/terms')
def terms():
    return """
    <html><body style="font-family:Arial;padding:20px;max-width:800px;margin:auto">
    <h1>Terms of Service - Poplul AI</h1>
    <p><b>Last Updated: December 13, 2026</b></p>
    <h3>1. Service</h3>
    <p>Poplul AI provides AI SEO tools for keyword analysis and content planning. Results are suggestions, not guarantees of ranking.</p>
    <h3>2. Use</h3>
    <p>You agree to use Poplul AI for lawful SEO purposes only. You are responsible for data you paste into the tool.</p>
    <h3>3. No Guarantee</h3>
    <p>SEO results depend on many factors. Poplul AI does not guarantee #1 ranking, traffic, or sales.</p>
    <h3>4. Changes</h3>
    <p>We may update these terms at any time. Continued use means you accept the updated terms.</p>
    <p><a href="/">Back to Dashboard</a></p>
    </body></html>
    """

# --- ML6 - CONSOLE KEYWORD DOCTOR ---
@app.route("/console-doctor")
def console_doctor():
    return """
    <html><body style="font-family:Arial;padding:20px;max-width:800px;margin:auto">
    <h1>ML6 - Console Keyword Doctor 🩺</h1>
    <p>Paste your Search Console queries here. Format: keyword, impressions, clicks, position</p>
    <p>Example: handmade soap, 5000, 10, 8.2</p>
    <textarea id="data" rows="8" style="width:100%">handmade soap, 5000, 10, 8.2
jamaican black soap, 2000, 150, 3.5
natural soap for dry skin, 800, 5, 9.1
vegan soap gift set, 300, 0, 12.0</textarea><br><br>
    <button onclick="analyze()" style="padding:10px;background:black;color:white;border:none">Analyze My Console</button>
    <pre id="out" style="white-space:pre-wrap;background:#f5f5f5;padding:15px"></pre>
    <script>
    function analyze(){
      let lines=document.getElementById('data').value.split('\\n');
      let out="=== POPLUL AI PRESCRIPTION ===\\n\\n";
      lines.forEach(l=>{
        let p=l.split(',');
        if(p.length<4) return;
        let kw=p[0].trim(), imp=parseFloat(p[1]), clicks=parseFloat(p[2]), pos=parseFloat(p[3]);
        let ctr=imp>0 ? ((clicks/imp)*100).toFixed(2) : 0;
        out+=`Keyword: ${kw}\\nImpressions: ${imp} | Clicks: ${clicks} | CTR: ${ctr}% | Position: ${pos}\\n`;
        if(imp>1000 && clicks<20){ out+=`DIAGNOSIS: High Impressions, No Clicks - TITLE PROBLEM\\nPRESCRIPTION: Your title is boring. Change to: 'Best ${kw} - [Add Number + Benefit] - Poplul AI' + Add meta description with benefit.\\n\\n`; }
        else if(pos>=4 && pos<=10){ out+=`DIAGNOSIS: EASY WIN - Page 1, Bottom (Position ${pos})\\nPRESCRIPTION: You are 0-3 spots from Top 3! Write new article: '10 Best ${kw} in 2026' + Add internal link + Add FAQ. You can rank Top 3 in 7 days.\\n\\n`; }
        else if(pos>10){ out+=`DIAGNOSIS: Page 2+ - Need New Article\\nPRESCRIPTION: Write new article targeting '${kw}' - 800 words, use keyword in title, first paragraph, and 1 heading.\\n\\n`; }
        else { out+=`DIAGNOSIS: WINNING - Top 3!\\nPRESCRIPTION: Keep it. Add more content to stay #1.\\n\\n`; }
      });
      out+="\\n=== NEW ARTICLE PLAN ===\\nPick the EASY WIN keyword above. Write: Title, Intro, 5 Benefits, FAQ, Call to Action.";
      document.getElementById('out').innerText=out;
    }
    </script>
    <p><a href="/">Back to Dashboard</a></p></body></html>
    """

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)
