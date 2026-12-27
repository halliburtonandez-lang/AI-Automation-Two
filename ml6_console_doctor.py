# ml6_console_doctor.py - BRAIN 2050 - Predictive + Self-Learning + Auto-Fix
# Ensemble: Decision Tree + Random Forest + Learned CTR Curves + Forecast
# Trains on ml6_training_10000.csv
# Fits main.py: ConsoleDoctor().diagnose(query, impressions, clicks, position)

import json
import os
import math
import re
from collections import defaultdict
from datetime import datetime

TRAINING_FILE = "ml6_training_10000.csv"
ALT_FILES = ["ml6_training_1000.csv", "ml6_training.csv", "training.csv"]
MEMORY_FILE = "ml6_memory.json"
FEEDBACK_FILE = "ml6_feedback.json"

class ConsoleDoctor:
    def __init__(self, training_file=None):
        self.history = []
        self.feedback = []  # what worked before - self-learning
        self.training_file = training_file or TRAINING_FILE
        self.learned = {}
        self.bucket_stats = {}
        self.models = []
        self.model_type = "learned-thresholds"
        self.training_rows = 0
        self.feature_importance = {}
        self.load_memory()
        self.load_feedback()
        self.train()

    def load_memory(self):
        try:
            if os.path.exists(MEMORY_FILE):
                with open(MEMORY_FILE, encoding="utf-8") as f:
                    d = json.load(f)
                    self.history = d if isinstance(d, list) else []
        except Exception:
            self.history = []

    def save_memory(self):
        try:
            with open(MEMORY_FILE, "w", encoding="utf-8") as f:
                json.dump(self.history, f, indent=2)
        except Exception:
            pass

    def load_feedback(self):
        # 2050: Brain remembers what YOU fixed and what worked
        try:
            if os.path.exists(FEEDBACK_FILE):
                with open(FEEDBACK_FILE, encoding="utf-8") as f:
                    d = json.load(f)
                    self.feedback = d if isinstance(d, list) else []
        except Exception:
            self.feedback = []

    def save_feedback(self, query, action_taken, result):
        # Call this later: ml6.save_feedback("plumber kingston", "Fixed Title", "Jumped 19->8 in 7 days")
        try:
            self.feedback.append({"query": query, "action": action_taken, "result": result, "at": datetime.now().isoformat(timespec="seconds")})
            with open(FEEDBACK_FILE, "w", encoding="utf-8") as f:
                json.dump(self.feedback[-200:], f, indent=2)
        except Exception:
            pass

    def _to_float_or_none(self, v):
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

    def _bucket(self, pos):
        if pos is None:
            return "no-pos"
        if pos <= 3:
            return "1-3"
        if pos <= 10:
            return "4-10"
        if pos <= 20:
            return "11-20"
        if pos <= 30:
            return "21-30"
        return "31+"

    # ---------- 2050: INTENT + VOICE + ENTITY + SEASON ----------
    def classify_intent(self, query):
        q = str(query or "").lower()
        if any(w in q for w in ["emergency", "urgent", "24 hour", "24hr", "near me", "nearby", "call now", "book now", "hire", "cost", "price", "quote"]):
            return "Transactional - Wants to call / hire NOW"
        if any(w in q for w in ["how to", "how do", "why", "what is", "what does", "fix", "repair", "diy", "guide", "tips", "steps"]):
            return "Informational - Wants a guide / answer"
        if any(w in q for w in ["best", "top", "review", "reviews", "vs", "versus", "compare", "cheapest", "affordable"]):
            return "Commercial - Comparing options"
        if any(w in q for w in ["kingston", "ocho rios", "montego bay", "jamaica", "spanish town", "portmore"]):
            return "Local - Wants someone nearby"
        if any(w in q for w in ["login", "contact", "phone number", "address", "opening hours"]):
            return "Navigational - Wants your contact / page"
        return "Informational - General search"

    def is_voice(self, query):
        q = str(query or "").lower()
        # Voice = long, natural, question form
        words = q.split()
        return len(words) >= 6 or q.startswith(("how ", "what ", "why ", "where ", "who ", "can ", "is ", "do ")) or "near me" in q or "hey google" in q

    def seasonality(self, query):
        q = str(query or "").lower()
        month = datetime.now().month
        if any(w in q for w in ["burst", "frozen", "heater", "cold", "leak"]):
            return "Seasonal: Winter spike - burst pipes / heaters. Fix BEFORE winter peak." if month in [11, 12, 1, 2] else "Seasonal: Will spike in winter. Prepare now."
        if any(w in q for w in ["ac", "air conditioning", "fan", "hot"]):
            return "Seasonal: Summer spike - AC. Fix BEFORE summer peak." if month in [5, 6, 7, 8] else "Seasonal: Will spike in summer. Prepare now."
        if "flood" in q or "hurricane" in q or "storm" in q:
            return "Seasonal: Hurricane season spike in Jamaica (Jun-Nov). Prepare content early."
        return "Not strongly seasonal"

    def intent_prescription(self, intent):
        if "Transactional" in intent:
            return " | INTENT: Show phone + Book Now at top."
        if "Informational" in intent:
            return " | INTENT: Answer in first paragraph + FAQ. Don't hard-sell first."
        if "Commercial" in intent:
            return " | INTENT: Add reviews + price range + comparison table."
        if "Local" in intent:
            return " | INTENT: Add area in Title + H1 + Map + local reviews."
        return ""

    # ---------- 2050: AUTO TITLE WRITER ----------
    def title_suggestions(self, query, intent, pos):
        q = str(query or "").strip()
        if not q:
            return []
        cap = q[0].upper() + q[1:] if len(q) > 1 else q.upper()
        if "Transactional" in intent:
            return [
                f"{cap} - Call Now | 24/7 Emergency Service",
                f"{cap} Near You - Fast Response, Free Quote",
                f"Emergency {cap} - Book in 60 Seconds",
            ]
        if "Informational" in intent:
            return [
                f"How to Fix {cap} - Step-by-Step Guide (2026)",
                f"{cap}: 5 Easy Steps That Actually Work",
                f"{cap} Explained - What to Do First",
            ]
        if "Commercial" in intent:
            return [
                f"Best {cap} - Reviews, Prices & Top Picks",
                f"{cap}: Which One Is Worth It? (Honest Comparison)",
                f"Top 5 {cap} in Jamaica - Ranked",
            ]
        return [
            f"{cap} - Complete Guide + Free Quote",
            f"{cap} in Jamaica - What You Need to Know",
            f"{cap}: Fast, Affordable & Trusted",
        ]

    def title_check(self, query, title):
        if not title:
            return ""
        t = str(title); q = str(query or "").lower()
        issues = []
        main = q.split()[0] if q.split() else ""
        if main and main not in t.lower():
            issues.append("Title missing keyword")
        if len(t) > 60:
            issues.append(f"Title {len(t)} chars - Google cuts at ~60")
        if len(t) < 30:
            issues.append(f"Title only {len(t)} chars - too short")
        return " | TITLE: OK" if not issues else " | TITLE: " + "; ".join(issues)

    def _features(self, pos, imp, ctr, ctr_vs_avg, z):
        return [pos, math.log1p(imp), ctr, ctr_vs_avg, z, 1 if imp >= 100 else 0, 1 if ctr == 0 and imp > 50 else 0, 1 if pos <= 10 else 0, 1 if 11 <= pos <= 20 else 0]

    def _label(self, pos, imp, ctr, avg_ctr, median_imp):
        if pos <= 10:
            return "PROTECT"
        if 11 <= pos <= 20 and imp >= median_imp * 0.5:
            return "HIGH"
        if pos <= 30:
            return "MEDIUM"
        return "LOW"

    def train(self):
        path = None
        if os.path.exists(self.training_file):
            path = self.training_file
        else:
            for a in ALT_FILES:
                if os.path.exists(a):
                    path = a
                    break
        self.learned = {"1-3": 22.0, "4-10": 6.0, "11-20": 1.8, "21-30": 0.8, "31+": 0.3, "median_impressions": 80.0}
        self.bucket_stats = {b: {"median_ctr": v, "mean_ctr": v, "std_ctr": 2.0, "count": 100, "median_imp": 80.0} for b, v in self.learned.items() if b != "median_impressions"}
        if path is None:
            print("ML6 2050: No CSV, using defaults. Upload ml6_training_10000.csv")
            return
        rows = []
        try:
            import pandas as pd
            df = pd.read_csv(path)
            cols = {c.lower().strip(): c for c in df.columns}
            def pick(*names):
                for n in names:
                    if n in cols:
                        return cols[n]
                return None
            c_q = pick("query", "keyword", "search query"); c_c = pick("clicks"); c_i = pick("impressions"); c_p = pick("position", "avg position", "average position")
            if not all([c_q, c_c, c_i, c_p]):
                print(f"ML6 2050: Missing cols: {list(df.columns)}")
                return
            for _, r in df.iterrows():
                try:
                    pos = self._to_float_or_none(r[c_p])
                    if pos is None:
                        continue
                    imp = self._to_int(r[c_i]); clk = self._to_int(r[c_c])
                    if imp <= 0:
                        continue
                    rows.append((str(r[c_q]), imp, clk, pos, clk / imp * 100))
                except Exception:
                    continue
        except Exception as e:
            print(f"ML6 2050: pandas failed {e}, trying csv")
            try:
                import csv
                with open(path, newline="", encoding="utf-8", errors="ignore") as f:
                    for raw in csv.DictReader(f):
                        d = {str(k).lower().strip(): v for k, v in raw.items()}
                        pos = self._to_float_or_none(d.get("position") or d.get("avg position"))
                        if pos is None:
                            continue
                        imp = self._to_int(d.get("impressions")); clk = self._to_int(d.get("clicks"))
                        if imp <= 0:
                            continue
                        rows.append((str(d.get("query") or d.get("keyword") or ""), imp, clk, pos, clk / imp * 100))
            except Exception as e2:
                print(f"ML6 2050: csv failed {e2}")
                return
        if not rows:
            print("ML6 2050: 0 usable rows")
            return
        self.training_rows = len(rows)
        print(f"ML6 2050: Loaded {len(rows)} rows from {path}")
        import statistics
        buckets = {}; all_imps = []
        for _, imp, _, pos, ctr in rows:
            buckets.setdefault(self._bucket(pos), []).append(ctr); all_imps.append(imp)
        all_imps_sorted = sorted(all_imps); median_imp = float(all_imps_sorted[len(all_imps_sorted)//2])
        self.learned["median_impressions"] = median_imp
        for b, vals in buckets.items():
            vals_s = sorted(vals); mid = len(vals_s)//2
            median = vals_s[mid] if len(vals_s) % 2 == 1 else (vals_s[mid-1]+vals_s[mid])/2
            mean = sum(vals)/len(vals); std = statistics.pstdev(vals) if len(vals) > 1 else 2.0
            if std < 0.5:
                std = 0.5
            self.learned[b] = round(median, 2)
            self.bucket_stats[b] = {"median_ctr": round(median, 2), "mean_ctr": round(mean, 2), "std_ctr": round(std, 2), "count": len(vals), "median_imp": median_imp}
        print(f"ML6 2050: Learned: {self.learned}")
        try:
            from sklearn.tree import DecisionTreeClassifier
            from sklearn.ensemble import RandomForestClassifier
            X, y = [], []
            for _, imp, clk, pos, ctr in rows:
                b = self._bucket(pos); st = self.bucket_stats.get(b, {"median_ctr": 1.0, "std_ctr": 2.0})
                avg = st["median_ctr"]; z = (ctr - avg) / max(st["std_ctr"], 0.5)
                X.append(self._features(pos, imp, ctr, ctr - avg, z)); y.append(self._label(pos, imp, ctr, avg, median_imp))
            if len(set(y)) >= 2:
                dt = DecisionTreeClassifier(max_depth=5, min_samples_leaf=20, random_state=42); dt.fit(X, y)
                rf = RandomForestClassifier(n_estimators=100, max_depth=6, min_samples_leaf=10, random_state=42, n_jobs=-1); rf.fit(X, y)
                self.models = [("tree", dt), ("forest", rf)]; self.model_type = "ensemble-tree+forest"
                names = ["position", "log_impressions", "ctr", "ctr_vs_avg", "z_score", "high_demand", "zero_click_trap", "page1", "page2"]
                iv = rf.feature_importances_
                self.feature_importance = {names[i]: round(float(iv[i]), 3) for i in range(len(names))}
                print(f"ML6 2050: Ensemble trained. Importance: {self.feature_importance}")
        except Exception as e:
            print(f"ML6 2050: sklearn failed {e} - using learned thresholds")
            self.models = []; self.model_type = "learned-thresholds"

    def diagnose(self, query, impressions, clicks, position, page=None, date=None, title=None, trend=None, cannibalization=None):
        imp = self._to_int(impressions); clk = self._to_int(clicks); pos = self._to_float_or_none(position)
        ctr = (clk / imp * 100) if imp > 0 else 0.0
        pos_display = f"{pos:.1f}" if pos is not None else "N/A"
        intent = self.classify_intent(query)
        voice = self.is_voice(query)
        season = self.seasonality(query)
        titles = self.title_suggestions(query, intent, pos if pos is not None else 20)
        base_source = f"ML6 2050 - {self.model_type} - trained on {self.training_rows} rows"

        # Self-learning: have we seen a similar fix work before?
        memory_note = ""
        for fb in self.feedback[-20:]:
            if str(fb.get("query", "")).lower() in str(query).lower() or str(query).lower() in str(fb.get("query", "")).lower():
                memory_note = f" | MEMORY: Last time for '{fb.get('query')}' you did '{fb.get('action')}' -> {fb.get('result')}"
                break

        if pos is None:
            r = {"query": query, "impressions": imp, "clicks": clk, "position": None, "position_display": "N/A",
                 "ctr_percent": round(ctr, 2), "ctr": round(ctr, 2), "opportunity": "No Position Data",
                 "action": "Check in Search Console - position is missing. Do not guess it.",
                 "optimism": "Cannot diagnose without position", "diagnosis": "No Position Data", "source": base_source,
                 "opportunity_score": 0, "confidence": 1.0, "expected_clicks_gain": 0, "explanation": "No position.",
                 "intent": intent, "page": page or "", "date": date or "", "title": title or "", "trend": trend or "Unknown",
                 "cannibalization": cannibalization or "No", "is_voice": voice, "seasonality": season,
                 "title_suggestions": titles, "forecast_30d": 0, "forecast_60d": 0, "forecast_90d": 0, "memory_note": memory_note}
            self.history.append(r); self.save_memory(); return r

        if imp < 20:
            r = {"query": query, "impressions": imp, "clicks": clk, "position": pos, "position_display": pos_display,
                 "ctr_percent": round(ctr, 2), "ctr": round(ctr, 2), "opportunity": "Too Little Data",
                 "action": f"Ignore for now - only {imp} impression(s). Wait until 20+ impressions. Google is just testing this query.{self.intent_prescription(intent)}",
                 "optimism": "Not enough data to diagnose", "diagnosis": "Too Little Data - Ignore", "source": base_source,
                 "opportunity_score": 5, "confidence": 0.95, "expected_clicks_gain": 0, "explanation": f"Only {imp} impressions - noise.",
                 "intent": intent, "page": page or "", "date": date or "", "title": title or "", "trend": trend or "Unknown",
                 "cannibalization": cannibalization or "No", "is_voice": voice, "seasonality": season,
                 "title_suggestions": titles, "forecast_30d": 0, "forecast_60d": 0, "forecast_90d": 0, "memory_note": memory_note}
            self.history.append(r); self.save_memory(); return r

        bucket = self._bucket(pos)
        st = self.bucket_stats.get(bucket, {"median_ctr": 1.0, "mean_ctr": 1.0, "std_ctr": 2.0, "count": 100})
        avg_ctr = st["median_ctr"]; ctr_vs_avg = ctr - avg_ctr; z = ctr_vs_avg / max(st["std_ctr"], 0.5)

        votes = {}
        if self.models:
            feats = [self._features(pos, imp, ctr, ctr_vs_avg, z)]
            for name, m in self.models:
                try:
                    p = str(m.predict(feats)[0]); votes[p] = votes.get(p, 0) + 1
                except Exception:
                    pass
            opportunity = max(votes, key=votes.get) if votes else "MEDIUM"
            confidence = max(votes.values()) / len(self.models) if self.models else 0.5
            if st["count"] >= 500:
                confidence = min(0.99, confidence + 0.15)
        else:
            if pos <= 3:
                opportunity = "PROTECT"
            elif pos <= 10:
                opportunity = "PROTECT"
            elif pos <= 20 and imp >= 50:
                opportunity = "HIGH"
            elif pos <= 30:
                opportunity = "MEDIUM"
            else:
                opportunity = "LOW"
            confidence = 0.6; votes = {opportunity: 1}

        cann_note = ""
        if cannibalization and cannibalization != "No":
            cann_note = f" | CANNIBALIZATION: {cannibalization} - Merge / redirect, don't just tweak title."
            confidence = max(0.5, confidence - 0.1)
        trend_note = ""
        if trend:
            if "Falling" in trend:
                trend_note = f" | TREND: {trend} - losing ground, fix NOW."
            elif "Rising" in trend:
                trend_note = f" | TREND: {trend} - already improving, protect."

        score = 0
        if 11 <= pos <= 20:
            score += 40
        elif pos <= 10:
            score += 20
        elif pos <= 30:
            score += 25
        else:
            score += 5
        if imp >= 500:
            score += 25
        elif imp >= 100:
            score += 15
        elif imp >= 50:
            score += 8
        if z < -1.0:
            score += 25
        elif z < -0.5:
            score += 12
        elif z < 0:
            score += 5
        if imp > 80 and clk == 0:
            score += 10
        if trend and "Falling" in trend:
            score += 10
        if cannibalization and cannibalization != "No":
            score -= 10
        if voice:
            score += 5  # voice queries are growing
        score = max(0, min(100, int(score)))

        target_ctr = avg_ctr * 0.8 if opportunity in ("HIGH", "MEDIUM") else avg_ctr
        expected_gain = max(0, int(imp * max(0, target_ctr - ctr) / 100))
        if opportunity == "HIGH":
            expected_gain = int(expected_gain * 1.3) + int(imp * 0.3 * target_ctr / 100)

        # 2050 FORECAST: 30/60/90 days - assumes fix in week 1, gradual rank lift
        if opportunity == "HIGH":
            forecast_30d = int(expected_gain * 0.6); forecast_60d = int(expected_gain * 1.2); forecast_90d = int(expected_gain * 1.8)
        elif opportunity == "MEDIUM":
            forecast_30d = int(expected_gain * 0.3); forecast_60d = int(expected_gain * 0.7); forecast_90d = int(expected_gain * 1.2)
        elif opportunity == "PROTECT":
            forecast_30d = int(imp * 0.05 * avg_ctr / 100); forecast_60d = forecast_30d * 2; forecast_90d = forecast_30d * 3
        else:
            forecast_30d = 0; forecast_60d = int(expected_gain * 0.3); forecast_90d = int(expected_gain * 0.8)

        if opportunity == "PROTECT":
            action = f"Protect Top {3 if pos <= 3 else 10} - Keep title, add 1 FAQ + 1 internal link. CTR {ctr:.2f}% vs peers {avg_ctr:.2f}%."
            optimism = "OPTIMISTIC - Already winning"
            if pos <= 3 and ctr < avg_ctr * 0.5:
                action += " | CTR TOO LOW vs peers - Title is boring, rewrite it"
        elif opportunity == "HIGH":
            action = f"Fix Title + H1 - will jump to Top 10. CTR {ctr:.2f}% vs peers {avg_ctr:.2f}%. Score {score}/100. Expected +{expected_gain} clicks."
            optimism = "OPTIMISTIC - Quick win, 7 days"
        elif opportunity == "MEDIUM":
            action = f"Add FAQ + Schema + Fix Meta. CTR {ctr:.2f}% vs peers {avg_ctr:.2f}%. Score {score}/100. Expected +{expected_gain} clicks."
            optimism = "MODERATE - Needs work"
        else:
            action = f"Rewrite Page - Too far to tweak. Pos {pos_display} beyond Page 3. New dedicated article. Score {score}/100."
            optimism = "LOW - Rewrite needed"
        if imp > 80 and clk == 0:
            action += " | 0 CLICKS - Title/Description mismatch vs peers"
        action += self.intent_prescription(intent) + self.title_check(query, title) + cann_note + trend_note + memory_note
        if voice:
            action += " | VOICE: This looks like a voice query - answer in 1 spoken sentence first, then details. Target Featured Snippet."
        action += f" | SEASON: {season}"
        action += f" | TRY THESE TITLES: 1) {titles[0]} | 2) {titles[1]} | 3) {titles[2]}"

        explanation = f"Pos {pos_display} + CTR {ctr:.2f}% vs peers {avg_ctr:.2f}% (z={z:.2f}). Intent: {intent}. Voice: {voice}. Trend: {trend or 'Unknown'}. Cannibalization: {cannibalization or 'No'}. Forecast 90d: +{forecast_90d} clicks if fixed."

        result = {
            "query": query, "impressions": imp, "clicks": clk, "position": pos, "position_display": pos_display,
            "ctr_percent": round(ctr, 2), "ctr": round(ctr, 2), "opportunity": opportunity, "action": action,
            "optimism": optimism, "diagnosis": f"{opportunity} - {optimism}", "source": base_source,
            "opportunity_score": score, "confidence": round(float(confidence), 2),
            "expected_clicks_gain": expected_gain, "explanation": explanation,
            "learned_avg_ctr": avg_ctr, "ctr_z_score": round(float(z), 2),
            "votes": votes, "feature_importance": self.feature_importance,
            "intent": intent, "page": page or "", "date": date or "", "title": title or "",
            "trend": trend or "Unknown", "cannibalization": cannibalization or "No",
            "is_voice": voice, "seasonality": season, "title_suggestions": titles,
            "forecast_30d": forecast_30d, "forecast_60d": forecast_60d, "forecast_90d": forecast_90d,
            "memory_note": memory_note,
        }
        self.history.append(result); self.save_memory(); return result

    def diagnose_csv_text(self, csv_text):
        results = []
        if not csv_text or not str(csv_text).strip():
            return results
        lines = [l.strip() for l in str(csv_text).strip().split("\n") if l.strip()]
        if not lines:
            return results
        idx_kw, idx_imp, idx_clicks, idx_pos = 0, 2, 1, 3
        idx_page, idx_date, idx_title = None, None, None
        start = 0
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
                elif "page" in c or "url" in c or "link" in c:
                    idx_page = i
                elif "date" in c or "month" in c:
                    idx_date = i
                elif "title" in c:
                    idx_title = i
            start = 1
        raw_rows = []
        for line in lines[start:]:
            parts = [p.strip() for p in line.replace("|", ",").replace(";", ",").split(",")]
            use_pos = idx_pos
            if not is_header and len(parts) == 5:
                use_pos = 4
            if len(parts) <= max(idx_kw, idx_imp, idx_clicks, use_pos):
                continue
            q = parts[idx_kw]
            if not q:
                continue
            page = parts[idx_page] if idx_page is not None and len(parts) > idx_page else ""
            date = parts[idx_date] if idx_date is not None and len(parts) > idx_date else ""
            title = parts[idx_title] if idx_title is not None and len(parts) > idx_title else ""
            raw_rows.append({"q": q, "imp": parts[idx_imp], "clk": parts[idx_clicks], "pos": parts[use_pos], "page": page, "date": date, "title": title})
        by_query_pages = defaultdict(set)
        for r in raw_rows:
            if r["page"]:
                by_query_pages[r["q"].lower()].add(r["page"])
        cann_map = {}
        for q, pages in by_query_pages.items():
            if len(pages) >= 2:
                cann_map[q] = f"{len(pages)} pages rank for same query: {', '.join(list(pages)[:3])}"
        by_query_dates = defaultdict(list)
        for r in raw_rows:
            if r["date"]:
                by_query_dates[r["q"].lower()].append(r)
        trend_map = {}
        for q, lst in by_query_dates.items():
            if len(lst) >= 2:
                try:
                    lst_sorted = sorted(lst, key=lambda x: x["date"])
                    first_pos = self._to_float_or_none(lst_sorted[0]["pos"]); last_pos = self._to_float_or_none(lst_sorted[-1]["pos"])
                    if first_pos is not None and last_pos is not None:
                        diff = last_pos - first_pos
                        if diff >= 3:
                            trend_map[q] = f"Falling: {first_pos:.1f} -> {last_pos:.1f}"
                        elif diff <= -3:
                            trend_map[q] = f"Rising: {first_pos:.1f} -> {last_pos:.1f}"
                        else:
                            trend_map[q] = f"Stable: {first_pos:.1f} -> {last_pos:.1f}"
                except Exception:
                    pass
        for r in raw_rows:
            ql = r["q"].lower()
            results.append(self.diagnose(r["q"], r["imp"], r["clk"], r["pos"], page=r["page"], date=r["date"], title=r["title"], trend=trend_map.get(ql, "Unknown"), cannibalization=cann_map.get(ql, "No")))
        results.sort(key=lambda d: d.get("opportunity_score", 0), reverse=True)
        return results

    def diagnose_batch(self, csv_text):
        return self.diagnose_csv_text(csv_text)

    def show_rules(self):
        print(f"ML6 2050 - {self.model_type} - trained on {self.training_rows} rows")
        print(f"Learned: {self.learned}")

    def load_from_github(self, csv_url=None):
        return None

if __name__ == "__main__":
    ml6 = ConsoleDoctor()
    ml6.show_rules()
    for t in [("emergency plumber kingston", 279, 2, 19.8), ("how to fix leaking pipe", 500, 10, 12.4), ("ocho rios beach", 5400, 200, 5.2), ("test keyword", 100, 5, "?"), ("arrive plumber online", 1, 0, 4.0)]:
        print(ml6.diagnose(*t))
