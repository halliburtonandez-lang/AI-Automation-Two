import re

with open("app.py", "r", encoding="utf-8") as f:
    code = f.read()

# FIX 1: clean_topic
old = re.search(r"# --- CORRECTED: INDEPENDENT TOPIC CLEANER ---\ndef clean_topic.*?return topic\.title\(\)", code, re.S)
new = '''# --- FIXED: Cleans URL -> Topic ---
def clean_topic(raw_title, url):
    s = (raw_title or url or "").strip()
    low = s.lower()
    if "rank finder" in low or "rankfinder" in low:
        return "Rank Finder"
    if "jamaican" in low and "grocery" in low:
        return "Jamaican Grocery"
    if "jamaicangrocery" in low.replace(" ", ""):
        return "Jamaican Grocery"
    t = low.replace("https://"," ").replace("http://"," ").replace("www."," ")
    t = t.replace(".com"," ").replace(".net"," ").replace(".org"," ").replace(".jm"," ")
    t = t.replace("/"," ").replace("-"," ").replace("|"," ").replace(":"," ").replace("_"," ")
    junk = ["easy","to","keywords","free","best","how","what","is","find","2026","com","https","http"]
    words = []
    seen = set()
    for w in t.split():
        if w not in junk and w not in seen and len(words) < 3:
            words.append(w)
            seen.add(w)
    topic = " ".join(words).strip()
    return topic.title() if len(topic) >= 2 else "Jamaican Grocery"'''
if old:
    code = code.replace(old.group(0), new)
    print("FIX 1 DONE: clean_topic replaced")
else:
    print("FIX 1 FAILED")

# FIX 2: Remove fake rating from Schema
code = code.replace(',"aggregateRating":{"@type":"AggregateRating","ratingValue":"4.9","reviewCount":"100"}', '')
code = code.replace(',"aggregateRating":{{"@type":"AggregateRating","ratingValue":"4.9","reviewCount":"100"}}', '')
print("FIX 2 DONE: fake rating removed from Schema")

# FIX 3: Remove fake 5-star line
code = code.replace('<p>⭐⭐⭐⭐⭐ <strong>5 Star - Rated 4.9 / 5</strong></p>', '<p><strong>What Our Customers Say</strong> - [OWNER - Add 1 real review here. If you have 0, delete this section.]</p>')
print("FIX 3 DONE: fake 4.9 line removed")

# FIX 4: EXAMPLE -> OWNER
code = code.replace("[EXAMPLE - REPLACE]", "[OWNER - ADD YOUR REAL DATA HERE]")
code = code.replace("[EXAMPLE - REPLACE WITH YOUR REAL REVIEW]", "[OWNER - ADD YOUR REAL REVIEW HERE - If you have 0 reviews, delete this section]")
code = code.replace("[EXAMPLE - PUT YOUR REAL PRICE HERE]", "[OWNER - ADD YOUR REAL PRICE HERE]")
code = code.replace("[EXAMPLE - REPLACE IMAGE]", "[OWNER - REPLACE IMAGE]")
code = code.replace("[EXAMPLE - REPLACE]", "[OWNER - ADD YOUR REAL DATA HERE]")
code = code.replace('ex_count = article.count("[EXAMPLE")', 'ex_count = article.count("[OWNER") + article.count("[EXAMPLE")')
print("FIX 4 DONE: EXAMPLE -> OWNER")

with open("app.py", "w", encoding="utf-8") as f:
    f.write(code)
print("DONE - Now run: python patch.py then python app.py")
