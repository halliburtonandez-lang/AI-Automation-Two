# gaps.py - V3 Gap Finder Page
import csv, glob, os
from flask import request

def register_gap_routes(app):
    @app.route("/gaps")
    def gaps_page():
        rows = []
        files = glob.glob("V3_SMART_GAPS_*.csv")
        if files:
            latest = max(files, key=os.path.getctime)
            try:
                with open(latest, encoding="utf-8", errors="ignore") as f:
                    rows = list(csv.DictReader(f))
            except:
                rows = []
        rows = sorted(rows, key=lambda x: float(x.get("money_score",0) or 0), reverse=True)
        q = request.args.get("q","").lower()
        if q:
            rows = [r for r in rows if q in r.get("keyword","").lower()]
        total_rev = sum(float(r.get("estimated_revenue",0) or 0) for r in rows)
        total = len(rows)
        html_rows = ""
        for i, r in enumerate(rows[:100], 1):
            html_rows += f"<tr style='border-top:1px solid #334155;'><td style='padding:10px;'>{i}</td><td style='padding:10px;'><b>{r.get('keyword','')}</b><br><small style='color:#94a3b8;'>{r.get('intent','')}</small></td><td style='padding:10px;'>{r.get('volume','')}</td><td style='padding:10px;'>${r.get('cpc','')}</td><td style='padding:10px;color:#facc15;font-weight:bold;'>${r.get('money_score','')}</td><td style='padding:10px;'>{r.get('trend','')}</td></tr>"
        if not rows:
            html_rows = "<tr><td colspan='6' style='padding:30px;text-align:center;color:#94a3b8;'>No CSV yet.<br>Run free_gap_finder.py on your computer, then upload the CSV to GitHub.<br>Then refresh here.</td></tr>"
        return f"""
        <div style="font-family:Arial;background:#0f172a;color:#fff;min-height:100vh;padding:20px;max-width:1000px;margin:auto;">
        <a href="/" style="color:#94a3b8;">Back to Dashboard</a>
        <h1>V3 Gap Finder - Money Score</h1>
        <p style="color:#94a3b8;">Total Gaps: {total} - Est. Revenue: ${total_rev:,.0f} / mo</p>
        <form method="get"><input name="q" value="{request.args.get('q','')}" placeholder="Search miami, roofing..." style="width:100%;padding:12px;border-radius:10px;border:0;background:#334155;color:#fff;"></form>
        <table style="width:100%;border-collapse:collapse;margin-top:16px;background:#1e293b;border-radius:12px;overflow:hidden;">
        <tr style="background:#020617;"><th style="padding:10px;text-align:left;">#</th><th style="padding:10px;text-align:left;">Keyword</th><th style="padding:10px;">Vol</th><th style="padding:10px;">CPC</th><th style="padding:10px;">Money</th><th style="padding:10px;">Trend</th></tr>
        {html_rows}
        </table>
        <p style="text-align:center;color:#64748b;font-size:12px;margin-top:20px;">V3 Gap Finder - Free Version - Upload CSV to update</p>
        </div>
        """
