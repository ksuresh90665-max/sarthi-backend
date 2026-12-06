import os, re, requests
from urllib.parse import quote
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

SELF_QA = {
    "tumhara naam": "Mera naam Sarthi hai! Main aapka apna AI dost hoon.",
    "your name": "Mera naam Sarthi hai! Main aapka apna AI dost hoon.",
    "who made you": "Mujhe Samar ne zero se train karke banaya hai!",
    "kisne banaya": "Mujhe Samar ne khud code aur train karke banaya hai!",
    "hello": "Namaste! Main Sarthi hoon, aapka apna AI dost. Bataiye aaj main aapki kya madad karoon?",
    "hi": "Hello! Bataiye aaj hum kya seekhein ya kaun sa sawaal hal karein?",
    "who are you": "Main Sarthi hoon—aapka apna banaya hua AI assistant!",
    "tum kaun ho": "Main Sarthi hoon, jise aapne khud banaya hai.",
    "suraj ko angrezi": "Suraj ko angrezi mein 'Sun' kehte hain.",
    "thank you": "Aapka swagat hai! Main hamesha aapki madad ke liye taiyar hoon."
}

def clean_txt(t):
    t = re.sub(r'<[^>]+>', '', t or '')
    t = re.sub(r'https?://\S+', '', t)
    return re.sub(r'\s+', ' ', t).strip()

def smart_search(q):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/122.0.0.0 Safari/537.36"}
    cq = re.sub(r'^(who is|what is|tell me about|define|explain|who was|what are)\s+(the\s+|a\s+|an\s+)?', '', q.lower().strip(), flags=re.I).rstrip("?.").strip() or q
    srcs, ans_list = [], []

    # 1. Wikipedia Action API (Direct Extracts - Server IP par kabhi block nahi hota)
    try:
        r = requests.get(
            "https://wikipedia.org",
            params={"action": "query", "generator": "search", "gsrsearch": cq, "gsrlimit": 2, "prop": "extracts", "exintro": 1, "explaintext": 1, "exsentences": 3, "format": "json"},
            headers=headers, timeout=6
        ).json()
        pages = r.get("query", {}).get("pages", {})
        for p in pages.values():
            ext = clean_txt(p.get("extract", ""))
            if ext and len(ext) > 25:
                ans_list.append(ext)
                srcs.append({"domain": "wikipedia.org", "icon": "https://google.com"})
                break
    except Exception:
        pass

    # 2. DuckDuckGo Lite HTML (Direct Mobile User-Agent)
    if not ans_list:
        try:
            r = requests.post("https://duckduckgo.com", data={"q": q}, headers=headers, timeout=6)
            snippets = re.findall(r'class=["\']result-snippet["\'][^>]*>(.*?)</td>', r.text, flags=re.S)
            links = re.findall(r'class=["\']result-url["\'][^>]*>(.*?)</span>', r.text, flags=re.S)
            for s in snippets[:2]:
                cs = clean_txt(s)
                if cs:
                    ans_list.append(cs)
            for lk in links[:3]:
                dom = clean_txt(lk).split("/")[0]
                if dom and "." in dom:
                    srcs.append({"domain": dom, "icon": f"https://google.com{dom}&sz=64"})
        except Exception:
            pass

    if ans_list:
        us, seen = [], set()
        for s in srcs:
            if s["domain"] not in seen:
                seen.add(s["domain"])
                us.append(s)
        return " ".join(ans_list[:2]), us[:4]

    return "Main is sawaal ko aur gehrai se samajh raha hoon—kripya isse thode aur aasan shabdon mein poochhein.", []

@app.route("/")
def home():
    return "Sarthi Live"

@app.route("/ask", methods=["POST"])
def ask():
    data = request.get_json(silent=True) or {}
    q = str(data.get("query", "")).strip()
    if not q:
        return jsonify({"reply": "Kripya apna sawaal likhein!", "sources": []})
    ql = q.lower()
    for k, v in SELF_QA.items():
        if k in ql:
            return jsonify({"reply": v, "sources": []})
    rep, srcs = smart_search(q)
    return jsonify({"reply": rep, "sources": srcs})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
