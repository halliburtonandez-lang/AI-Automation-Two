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
