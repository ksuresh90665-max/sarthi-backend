import os, re, requests
from urllib.parse import quote
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

CREATOR = "Mujhe Samar Patial (समर पटियाल) ne 6 December 2026 ko zero se train aur code karke banaya hai!"

EXACT_QA = {
    "hello": "Namaste! Main Sarthi hoon, bataiye main aapki kya madad karoon?",
    "hi": "Hello! Bataiye aaj hum kya seekhein?",
    "namaste": "Namaste! Main Sarthi hoon, aapka apna AI dost.",
    "tum pagal ho kya": "Main bilkul theek hoon! Aap jo bhi sawaal poochhenge, main uska sahi jawaab dhoondhne ki poori koshish karunga.",
    "pagal ho kya": "Main aapka AI dost Sarthi hoon—bataiye aapko kis sawaal ka jawaab chahiye?"
}

# Hinglish se sateek English search terms banana taaki Wikipedia hamesha sahi article khole
SMART_MAP = {
    "prime minister of india": "Prime Minister of India",
    "pm of india": "Prime Minister of India",
    "bharat ke pm": "Prime Minister of India",
    "bharat ke pradhan mantri": "Prime Minister of India",
    "president of india": "President of India",
    "bharat ke president": "President of India",
    "bharat ke rashtrapati": "President of India",
    "chief minister of punjab": "Chief Minister of Punjab, India",
    "punjab ke cm": "Chief Minister of Punjab, India"
}

def translate_query(q):
    ql = q.lower().strip().rstrip("?.!")
    for k, v in SMART_MAP.items():
        if k in ql:
            return v
    # Hinglish shabdon ko saaf English keywords mein badalna
    replacements = {
        "bharat ke": "India", "bharat ka": "India", "kaun hai": "", "kya naam hai": "",
        "abhi": "", "aaj": "", "ke baare mein": "", "batao": "", "who is": "", "what is": "", "the": ""
    }
    clean = ql
    for word, rep in replacements.items():
        clean = re.sub(r'\b' + re.escape(word) + r'\b', rep, clean)
    return re.sub(r'\s+', ' ', clean).strip() or q

def fetch_knowledge(q):
    ql = q.lower().strip().rstrip("?.!")
    if ql in EXACT_QA:
        return EXACT_QA[ql], []
    if any(w in ql for w in ["kisne banaya", "who made", "who created", "kab banaya", "creator", "about you", "apne bare"]):
        return CREATOR, []
    if any(w in ql for w in ["your name", "tumhara naam", "who are you", "tum kaun"]):
        return "Mera naam Sarthi hai! Main aapka apna AI assistant hoon, jise Samar Patial ne banaya hai.", []

    topic = translate_query(q)
    headers = {"User-Agent": "SarthiAI/2.0 (Contact: samar@sarthi.ai)"}

    # 1. Wikipedia Direct Summary & Search
    try:
        s = requests.get("https://wikipedia.org", params={"action": "query", "list": "search", "srsearch": topic, "srlimit": 1, "format": "json"}, headers=headers, timeout=6).json()
        hits = s.get("query", {}).get("search", [])
        if hits:
            title = hits[0]["title"]
            p = requests.get("https://wikipedia.org", params={"action": "query", "prop": "extracts", "exintro": 1, "explaintext": 1, "exsentences": 3, "titles": title, "format": "json"}, headers=headers, timeout=6).json()
            pages = p.get("query", {}).get("pages", {})
            for pg in pages.values():
                ext = pg.get("extract", "").strip()
                if ext:
                    return ext, ["https://google.com", "https://google.com"]
    except Exception:
        pass

    return f"{topic}: Is vishay par mukhya jaankari upalabdh hai—kripya thoda aur vistar se poochhein.", []

@app.route("/")
def home():
    return "Sarthi Final Brain Live"

@app.route("/ask", methods=["POST"])
def ask():
    data = request.get_json(silent=True) or {}
    q = str(data.get("query", "")).strip()
    if not q:
        return jsonify({"reply": "Kripya apna sawaal likhein!", "sources": []})
    rep, icons = fetch_knowledge(q)
    return jsonify({"reply": rep, "sources": icons})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
    
