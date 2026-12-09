import os, re, requests
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

CREATOR = "Mujhe Samar Patial (समर पटियाल, जन्म तिथि: 31 May 2012, निवासी: Mehangerwal, Hoshiarpur, Punjab, India) ne 6 December 2026 ko zero se code aur train karke banaya hai!"

FACTS = {
    "prime minister of india": "Narendra Modi is the current Prime Minister of India.",
    "pm of india": "Narendra Modi is the current Prime Minister of India.",
    "bharat ke pm": "Narendra Modi Bharat ke vartaman Pradhan Mantri hain.",
    "president of india": "Droupadi Murmu is the current President of India.",
    "bharat ke president": "Droupadi Murmu Bharat ki vartaman Rashtrapati hain.",
    "cm of punjab": "Bhagwant Mann is the current Chief Minister of Punjab.",
    "chief minister of punjab": "Bhagwant Mann is the current Chief Minister of Punjab.",
    "punjab ke cm": "Bhagwant Mann Punjab ke vartaman Mukhyamantri hain.",
    "how can i help you": "Main aapki padhai, web search, translation, aur har sawaal ka jawaab dene mein madad kar sakta hoon!"
}

def smart_reply(q):
    ql = q.lower().strip().rstrip("?.!")
    if ql in ["hello", "hi", "namaste", "sat sri akal"]:
        return "Namaste! Main Sarthi hoon, jise Samar Patial ne banaya hai. Bataiye aaj main aapki kya madad karoon?", []
    if any(w in ql for w in ["who made", "who created", "kisne banaya", "kab banaya", "creator", "founder", "about you", "samar patial"]):
        return CREATOR, []
    if any(w in ql for w in ["your name", "tumhara naam", "who are you", "tum kaun"]):
        return "Mera naam Sarthi hai! Main aapka apna independent AI hoon, jise Samar Patial ne banaya hai.", []

    # Math Engine
    m_str = re.sub(r'multiply by|multiply|into|guna', '*', ql)
    m_str = re.sub(r'plus|jod', '+', m_str)
    m_str = re.sub(r'minus|ghata', '-', m_str)
    m_str = re.sub(r'divided by|divide by|divide', '/', m_str)
    m = re.search(r'(\d+(?:\.\d+)?)\s*([+\-*/])\s*(\d+(?:\.\d+)?)', m_str)
    if m:
        a, op, b = float(m.group(1)), m.group(2), float(m.group(3))
        ans = a*b if op=='*' else a+b if op=='+' else a-b if op=='-' else (a/b if b!=0 else "Infinity")
        return f"Iska jawaab hai: {int(ans) if isinstance(ans, float) and ans.is_integer() else ans}", []

    # Translation Engine (Hindi / English / Punjabi)
    tr = re.match(r'^(.+?)\s+ko\s+(hindi|english|angrezi|punjabi)\s+mein\s+kya\s+(?:kahate|kehte)\s+hain$', ql)
    if tr:
        word, lang = tr.group(1).strip(), tr.group(2).lower()
        pair = "en|hi" if lang == "hindi" else ("en|pa" if lang == "punjabi" else "hi|en")
        try:
            res = requests.get(f"https://translated.net{word}&langpair={pair}", timeout=5).json()
            txt = res.get("responseData", {}).get("translatedText", "")
            if txt:
                return f"'{word}' ko {tr.group(2)} mein '{txt}' kehte hain.", []
        except Exception:
            pass

    icons = ["https://google.com", "https://google.com"]
    for k, v in FACTS.items():
        if k in ql:
            return v, icons

    # Wikipedia Deep Search + Summary
    topic = re.sub(r'^(who is|what is|tell me about|define|explain|who was|what are|bharat ke|kaun hai|abhi|kya hai)\s+(the\s+|a\s+|an\s+)?', '', ql).strip() or q
    headers = {"User-Agent": "SarthiAI/3.0 (SamarPatialApp)"}
    try:
        s = requests.get("https://wikipedia.org", params={"action": "query", "list": "search", "srsearch": topic, "srlimit": 1, "format": "json"}, headers=headers, timeout=6).json()
        hits = s.get("query", {}).get("search", [])
        if hits:
            title = hits[0]["title"]
            p = requests.get("https://wikipedia.org", params={"action": "query", "prop": "extracts", "exintro": 1, "explaintext": 1, "exsentences": 3, "titles": title, "format": "json"}, headers=headers, timeout=6).json()
            for pg in p.get("query", {}).get("pages", {}).values():
                ext = pg.get("extract", "").strip()
                if ext:
                    return ext, icons
    except Exception:
        pass

    return f"'{topic}' ke baare mein mukhya jaankari yahi hai ki yeh ek mahatvapurna vishay hai—kripya thoda aur vistar se poochhein.", []

@app.route("/")
def home():
    return "Sarthi Zero-Key Live!"

@app.route("/ask", methods=["POST"])
def ask():
    data = request.get_json(silent=True) or {}
    q = str(data.get("query", "")).strip()
    if not q:
        return jsonify({"reply": "Kripya apna sawaal poochhein!", "sources": []})
    rep, icons = smart_reply(q)
    return jsonify({"reply": rep, "sources": icons})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
    
