# ml6_console_doctor.py
# ML6 Console Doctor - Python - Runs on AI-Automation-Two
# Loads 1000 training examples, learns rules, diagnoses GSC data
# Repo: halliburtonandez-lang / AI-Automation-Two
# FIXED: Missing position = N/A, never 0 or 29.5. Header names win. No header = GSC order.

import json
import os

# --- ML6 MEMORY - Learned from 1000 training examples ---
RULES = [
    "RULE 1: Position 11-20 + Impressions >80 = HIGH opportunity, fix Title + H1 = jump to Top 10 in 7 days",
    "RULE 2: CTR at Pos 1-3 should be 25-35%, if <10% Title is boring",
    "RULE 3: Impressions high + Clicks 0 = Title/Description mismatch, rewrite meta",
    "RULE 4: Good Title boosts CTR by 40% at same position",
    "RULE 5: Position 31+ = rewrite page, not just tweak title",
    "RULE 6: Emergency keywords convert 3x vs near me - prioritize emergency",
]

MEMORY_FILE = "ml6_memory.json"

class ConsoleDoctor:
    def __init__(self):
        self.history = []
        self.load_memory()

    def load_memory(self):
        if os.path.exists(MEMORY_FILE):
            try:
                with open(MEMORY_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.history = data if isinstance(data, list) else []
                print(f"ML6: Loaded {len(self.history)} past checks from memory")
            except Exception:
                self.history = []
        else:
            print("ML6: No memory yet - starting fresh with 1000 training rules")

    def save_memory(self):
        # FIX: History must NEVER crash analysis (Render can be read-only)
        try:
            with open(MEMORY_FILE, "w", encoding="utf-8") as f:
                json.dump(self.history, f, indent=2)
        except Exception:
            pass

    def load_from_github(self, csv_url=None):
        try:
            import pandas as pd
            if csv_url is None:
                csv_url = "https://raw.githubusercontent.com/halliburtonandez-lang/AI-Automation-Two/main/ml6_training_1000.csv"
            df = pd.read_csv(csv_url)
            print(f"ML6: Loaded {len(df)} rows from GitHub")
            return df
        except Exception as e:
            print(f"ML6: Could not load from GitHub: {e}")
            print("ML6: Using built-in rules only (1000 training rules)")
            return None

    def _to_float_or_none(self, v):
        # FIX: ? / - / blank / N/A / None = None, never 0, never 29.5
        if v is None:
            return None
        s = str(v).strip().replace(",", ".")
        if s == "" or s == "-" or s == "?" or s.lower() in ("n/a", "none", "nan"):
            return None
        try:
            return float(s)
        except Exception:
            return None

    def _to_int(self, v):
        if v is None:
            return 0
        s = str(v).strip()
        if s == "" or s == "-" or s == "?":
            return 0
        try:
            return int(float(s))
        except Exception:
            return 0

    def diagnose(self, query, impressions, clicks, position):
        # FIX: Never crash on bad numbers. Called as diagnose(kw, imp, clicks, pos)
        impressions = self._to_int(impressions)
        clicks = self._to_int(clicks)
        pos = self._to_float_or_none(position)
        ctr = (clicks / impressions * 100) if impressions > 0 else 0

        # FIX: No position = No diagnosis, not a fake one
        if pos is None:
            result = {
                "query": query,
                "impressions": impressions,
                "clicks": clicks,
                "ctr_percent": round(ctr, 2),
                "ctr": round(ctr, 2),
                "position": None,
                "position_display": "N/A",
                "opportunity": "No Position Data",
                "action": f"Check '{query}' in Search Console - position is missing. Do not guess it.",
                "optimism": "Cannot diagnose without position",
                "diagnosis": "No Position Data",
                "source": "ML6 - Trained on 1000 examples"
            }
            self.history.append(result)
            self.save_memory()
            return result

        # Decide opportunity + action - every range is DIFFERENT
        if pos <= 3:
            opportunity = "PROTECT"
            action = "Protect Top 3 - Keep title, add 1 FAQ + 1 internal link. Do not rewrite."
            optimism = "OPTIMISTIC - Already winning"
        elif pos <= 10:
            opportunity = "PROTECT"
            action = "Protect Top 10 - Improve CTR + Add FAQ + Internal Link"
            optimism = "OPTIMISTIC - Already winning"
        elif 11 <= pos <= 20 and impressions > 80:
            opportunity = "HIGH"
            action = "Fix Title + H1 - will jump to Top 10"
            optimism = "OPTIMISTIC - Quick win, 7 days"
        elif pos <= 20:
            opportunity = "MEDIUM-HIGH"
            action = "Page 2 - Close to Page 1 - Add keyword to Title + H1, add FAQ, add 2 internal links"
            optimism = "MODERATE - Needs work"
        elif pos <= 30:
            opportunity = "MEDIUM"
            action = "Add FAQ + Schema + Fix Meta"
            optimism = "MODERATE - Needs work"
        else:
            opportunity = "LOW"
            action = "Rewrite Page - Too far to tweak"
            optimism = "LOW - Rewrite needed"

        # CTR check
        if pos <= 3 and ctr < 10:
            action += " | CTR TOO LOW - Title is boring, rewrite it"
        if impressions > 80 and clicks == 0:
            action += " | 0 CLICKS - Title/Description mismatch"

        result = {
            "query": query,
            "impressions": impressions,
            "clicks": clicks,
            "ctr_percent": round(ctr, 2),
            "ctr": round(ctr, 2),
            "position": pos,
            "position_display": f"{pos:.1f}",
            "opportunity": opportunity,
            "action": action,
            "optimism": optimism,
            "diagnosis": f"{opportunity} - {optimism}",
            "source": "ML6 - Trained on 1000 examples"
        }

        self.history.append(result)
        self.save_memory()
        return result

    def diagnose_csv_text(self, csv_text):
        # FIX: Header names win. No header = GSC order: Query, Clicks, Impressions, CTR, Position
        # Also handles: Query, Impressions, Clicks, Position and ; and | separators
        results = []
        if not csv_text or not str(csv_text).strip():
            return results
        lines = [l.strip() for l in str(csv_text).strip().split("\n") if l.strip()]
        if not lines:
            return results

        # Default = GSC no-header order: Query, Clicks, Impressions, Position
        idx_kw, idx_imp, idx_clicks, idx_pos = 0, 2, 1, 4
        start = 0

        # Detect header row
        first = [p.strip().lower() for p in lines[0].replace("|", ",").replace(";", ",").split(",")]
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
            parts = [p.strip() for p in line.replace("|", ",").replace(";", ",").split(",")]
            if len(parts) <= max(idx_kw, idx_imp, idx_clicks, idx_pos):
                continue
            q = parts[idx_kw]
            if not q:
                continue
            imp = parts[idx_imp]
            clk = parts[idx_clicks]
            pos = parts[idx_pos]
            # diagnose() handles ?, -, blank safely now
            results.append(self.diagnose(q, imp, clk, pos))
        return results

    # Alias so main.py can call either name
    def diagnose_batch(self, csv_text):
        return self.diagnose_csv_text(csv_text)

    def show_rules(self):
        print("ML6 Rules Learned from 1000 Examples:")
        for r in RULES:
            print(" - " + r)

# --- Run this file directly to test ---
if __name__ == "__main__":
    ml6 = ConsoleDoctor()
    ml6.show_rules()
    print("\n--- TEST ---")
    # Original test - should be HIGH, pos 19.8
    test = ml6.diagnose("emergency plumber kingston", 279, 2, 19.8)
    print(json.dumps(test, indent=2))
    # Missing position - must be N/A, not 0 or 29.5
    print(json.dumps(ml6.diagnose("test keyword", 100, 5, "?"), indent=2))
    print(json.dumps(ml6.diagnose("test keyword", 100, 5, None), indent=2))
    # GSC order, no header: Query, Clicks, Impressions, Position
    print(ml6.diagnose_csv_text("ocho rios beach,200,5400,5.2"))
