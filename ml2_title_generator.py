# ML2 - Title Generator
# ML4 = CHECKS a title. ML2 = CREATES a title.
# Training Data = Your Notebook - Tiny Page for Tiny Place

ML2_TRAINING_DATA = [
    {"place": "Fairhaven", "state": "Alaska", "service": "Plumber", "zip": "99821",
     "good_title": "Fairhaven, Alaska Plumber Near Me - 24/7, 45 Min",
     "rule": "Place + State + Service + Near Me + 45 Min"},
    {"place": "Cohen Drive", "state": "Alaska", "service": "Plumber", "zip": "99821",
     "good_title": "Cohen Drive, Alaska Plumber Near Me - 24/7, 45 Min",
     "rule": "Micro place beats big city. Cohen Drive beats Juneau."},
    {"place": "Auke Bay", "state": "Alaska", "service": "Plumber", "zip": "99821",
     "good_title": "Auke Bay, Alaska Plumber Near Me - 24/7, 45 Min",
     "rule": "Place must be in Title + Content, not just Rank Math"},
    {"place": "Tee Harbor", "state": "Alaska", "service": "Plumber", "zip": "99801",
     "good_title": "Tee Harbor, Alaska Plumber Near Me - 24/7, 45 Min",
     "rule": "Right Zip on Right Page. Tee Harbor = 99801, NOT 99821"},
    {"place": "Highgate", "state": "St Mary", "service": "Plumber", "zip": "St Mary",
     "good_title": "Highgate, St Mary Plumber Near Me - 24/7, 45 Min",
     "rule": "Gap = Win. No Page in Highgate, Google shows St Mary. Make Highgate Page, you win."},
    {"place": "Guinea Corn", "state": "Clarendon", "service": "Plumber", "zip": "Clarendon",
     "good_title": "Guinea Corn, Clarendon Plumber Near Me - 24/7, 45 Min",
     "rule": "Micro Niche all the way down."},
]

def generate_title(place, service, zip_code, state):
    clean_place = place.strip()
    title = f"{clean_place}, {state} {service} Near Me - 24/7, 45 Min"
    permalink = f"{clean_place.lower().replace(' ', '-')}-{state.lower()}-{service.lower()}-near-me"
    focus_keyword = f"{clean_place} {state} {service}"
    return {
        "title": title,
        "permalink": permalink,
        "focus_keyword": focus_keyword,
        "zip": zip_code,
        "length_check": "GOOD - Under 60 chars" if len(title) <= 60 else "TOO LONG",
        "ml2_rule": "Tiny Page for Tiny Place. Place in Title wins over big city."
    }

if __name__ == "__main__":
    print(generate_title("Cohen Drive", "Plumber", "99821", "Alaska"))
    print(generate_title("Highgate", "Plumber", "St Mary", "St Mary"))
