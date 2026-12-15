from flask import Flask, request, jsonify, render_template_string
import json, os, glob, urllib.request, re, time
from datetime import datetime

app = Flask(__name__)
HISTORY_FILE = "history.json"

def load_training_data():
    all_data = []
    for file in sorted(glob.glob("training_data_*.json")):
        try:
            with open(file, 'r') as f:
                data = json.load(f)
                if isinstance(data, list):
                    all_data.extend(data)
                elif isinstance(data, dict):
                    all_data.append(data)
        except:
            pass
    return all_data

TRAINING_DATA = load_training_data()

def find_similar_case(new_page):
    best = None
    best_score = -1
    for case in TRAINING_DATA:
        try:
            score = 0
            if str(case.get("title_ok")) == str(new_page.get("title_ok")): score += 1
            if str(case.get("meta_description_ok")) == str(new_page.get("meta_description_ok")): score += 1
            if str(case.get("h1_count")) == str(new_page.get("h1_count")): score += 1
            if str(case.get("mobile_ok")) == str(new_page.get("mobile_ok")): score += 1
            if abs(float(case.get("bounce_rate", 0)) - float(new_page.get("bounce_rate", 0))) < 10: score += 1
            if abs(float(case.get("page_speed_sec", 0)) - float(new_page.get("page_speed_sec", 0))) < 1: score += 1
            if score > best_score:
                best_score = score
                best = case
        except:
            pass
    return best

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
    try:
        v = str(v).strip().replace("?", "").strip()
        if v == "" or v == "-":
            return default
        return float(v)
    except:
        return default

SAVED_FILE = "saved_sites.json"
def load_saved():
    try:
        with open(SAVED_FILE) as f: return json.load(f)
    except: return []
def save_saved(sites):
    with open(SAVED_FILE, "w") as f: json.dump(sites, f)

def check_trust_sign
