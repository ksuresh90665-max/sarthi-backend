  from flask import Flask, request, jsonify
from flask_cors import CORS
import requests, re, os
import xml.etree.ElementTree as ET
from urllib.parse import quote

app = Flask(__name__)
CORS(app)

SELF_QA = {
    "your name": "Mera naam Sarthi hai! Main aapka banaya hua independent AI assistant hoon.",
    "naam kya": "Mera naam Sarthi hai! Main aapka apna AI dost hoon.",
    "who made you": "Mujhe Samar ne zero se train karke banaya hai!",
    "kisne banaya": "Mujhe Samar ne khud code aur train karke banaya hai!",
    "hello": "Namaste! Main Sarthi hoon, aapka apna AI dost. Main aapki kya madad kar sakta hoon?",
    "hi": "Hello! Bataiye aaj hum kya seekhein ya kaun sa sawaal hal karein?",
    "who are you": "Main Sarthi hoon—aapka apna banaya hua 100% independent AI assistant!",
    "tum kaun ho": "Main Sarthi hoon, jise aapne khud zero se train karke banaya hai.",
    "firewall": "A firewall acts as a security guard between the internet and your PC, blocking unauthorized access.",
    "photosynthesis": "Photosynthesis is the process by which green plants make their own food using sunlight, water, and CO2.",
    "happy prince": "The Happy Prince lived in a palace where no sorrow was allowed, so his courtiers called him the Happy Prince.",
    "thank you": "Aapka swagat hai! Main hamesha aapki madad ke liye taiyar hoon."
}

def clean_html(raw):
    return re.sub(r'<[^>]+>', '', raw or '').strip()

def search_google_and_web(q):
    headers = {"User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0.0.0 Mobile Safari/537.36"}
    clean_q = re.sub(r'^(who is|what is|tell me about|define|explain|who was|what are)\s+(the\s+|a\s+|an\s+)?', '', q.lower().strip(), flags=re.I).rstrip("?.").strip() or q
    srcs, parts = [], []

    try:
        os_res = requests.get(f"https://wikipedia.org{quote(clean_q)}&limit=2&format=json", headers=headers, timeout=5).json()
        if len(os_res) > 1 and os_res[1]:
            sum_res = requests.get(f"https://wikipedia.org{quote(os_res[1][0])}", headers=headers, timeout=5).json()
            ext = sum_res.get("extract", "").strip()
            if ext:
                parts.append(". ".join(ext.split(". ")[:2]) + ".")
                srcs.append({"domain": "wikipedia.org", "icon": "https://google.com"})
    except Exception:
        pass

    try:
        g_res = requests.get(f"https://google.com{quote(q)}&hl=en-IN&gl=IN&ceid=IN:en", headers=headers, timeout=6)
        root = ET.fromstring(g_res.content)
        g_lines = []
        for it in root.findall(".//item")[:4]:
            title = clean_html(it.findtext("title"))
            src_el = it.find("source")
            dom = (src_el.attrib.get("url", "https://google.com") if src_el is not None else "https://google.com").split("//")[-1].split("/")[0]
            if dom:
                srcs.append({"domain": dom, "icon": f"https://google.com{dom}&sz=64"})
            if title:
                ct = title.rsplit(" - ", 1)[0].strip()
                if ct and ct not in g_lines:
                    g_lines.append(ct)
        if g_lines and not parts:
            parts.append(" • ".join(g_lines[:3]) + ".")
    except Exception:
        pass

    if parts:
        unique_srcs, seen = [], set()
        for s in srcs:
            if s["domain"] not in seen:
                seen.add(s["domain"])
                unique_srcs.append(s)
        return " ".join(parts), unique_srcs[:4]

    return f"Google search par '{q}' ke liye abhi network slow hai, kripya 2 second baad phir poochhein!", []

@app.route("/")
def home():
    return "Sarthi Fast Google Server Live!"

@app.route("/ask", methods=["POST"])
def ask():
    data = request.get_json(silent=True) or {}
    q = str(data.get("query", "")).strip()
    if not q:
        return jsonify({"reply": "Kuch poochhein!", "sources": []})
    ql = q.lower()
    for k, v in SELF_QA.items():
        if k in ql:
            return jsonify({"reply": v, "sources": []})
    rep, srcs = search_google_and_web(q)
    return jsonify({"reply": rep, "sources": srcs})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
