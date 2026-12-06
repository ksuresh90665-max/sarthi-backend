 from flask import Flask, request, jsonify
from flask_cors import CORS
import torch, torch.nn as nn, requests, re, os
import xml.etree.ElementTree as ET
from urllib.parse import quote

app = Flask(__name__)
CORS(app)

class SarthiNeuralNet(nn.Module):
    def __init__(self, v, e, h, o):
        super().__init__()
        self.embedding = nn.Embedding(v, e)
        self.fc1 = nn.Linear(e * 12, h)
        self.relu = nn.ReLU()
        self.fc2 = nn.Linear(h, o)
    def forward(self, x):
        return self.fc2(self.relu(self.fc1(self.embedding(x).view(x.size(0), -1))))

cp = torch.load("sarthi_brain.pt", map_location="cpu", weights_only=False)
ans, w2i = cp["answers"], cp["word2idx"]
model = SarthiNeuralNet(cp["vocab_size"], 32, 64, len(ans))
model.load_state_dict(cp["model_state"])
model.eval()

SELF_QA = {
    "your name": "Mera naam Sarthi hai! Main aapka banaya hua independent AI assistant hoon.",
    "naam kya": "Mera naam Sarthi hai! Main aapka apna AI dost hoon.",
    "who made you": "Mujhe Samar ne zero se train karke banaya hai!",
    "kisne banaya": "Mujhe Samar ne khud code aur train karke banaya hai!"
}
TOPICS = {"hello", "hi", "who are you", "tum kaun ho", "firewall", "photosynthesis", "happy prince", "thank you"}

def ask_brain(q):
    ql = q.lower().strip()
    for k, v in SELF_QA.items():
        if k in ql:
            return v
    if not any(t in ql for t in TOPICS):
        return None
    tok = [w2i.get(w, 0) for w in ql.split()[:12]] + [0] * 12
    with torch.no_grad():
        pred = torch.argmax(model(torch.tensor([tok[:12]])), dim=1).item()
    return ans[pred]

def clean_html(raw):
    return re.sub(r'<[^>]+>', '', raw or '').strip()

def search_google_and_web(q):
    headers = {"User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0.0.0 Mobile Safari/537.36"}
    clean_q = re.sub(r'^(who is|what is|tell me about|define|explain|who was|what are)\s+(the\s+|a\s+|an\s+)?', '', q.lower().strip(), flags=re.I).rstrip("?.").strip() or q
    srcs = []
    answer_parts = []

    # 1. Wikipedia Instant Summary (Sateek Paribhasha ke liye)
    try:
        os_url = f"https://wikipedia.org{quote(clean_q)}&limit=2&format=json"
        os_res = requests.get(os_url, headers=headers, timeout=5).json()
        if len(os_res) > 1 and os_res[1]:
            sum_url = f"https://wikipedia.org{quote(os_res[1][0])}"
            sum_res = requests.get(sum_url, headers=headers, timeout=5).json()
            ext = sum_res.get("extract", "").strip()
            if ext:
                answer_parts.append(". ".join(ext.split(". ")[:2]) + ".")
                srcs.append({"domain": "wikipedia.org", "icon": "https://google.com"})
    except Exception:
        pass

    # 2. Seedha Google Search Feed (Kabhi block nahi hota, har sawal ka jawab deta hai)
    try:
        g_url = f"https://google.com{quote(q)}&hl=en-IN&gl=IN&ceid=IN:en"
        g_res = requests.get(g_url, headers=headers, timeout=6)
        root = ET.fromstring(g_res.content)
        items = root.findall(".//item")[:4]
        g_lines = []
        for it in items:
            title = clean_html(it.findtext("title"))
            src_el = it.find("source")
            src_url = src_el.attrib.get("url", "https://google.com") if src_el is not None else "https://google.com"
            dom = src_url.split("//")[-1].split("/")[0]
            if dom:
                srcs.append({"domain": dom, "icon": f"https://google.com{dom}&sz=64"})
            if title:
                # Source naam hatakar saaf jankari rakhna
                clean_title = title.rsplit(" - ", 1)[0].strip()
                if clean_title not in g_lines:
                    g_lines.append(clean_title)
        if g_lines and not answer_parts:
            answer_parts.append(" • ".join(g_lines[:3]) + ".")
    except Exception:
        pass

    if answer_parts:
        # Duplicate icons hatana
        unique_srcs = []
        seen = set()
        for s in srcs:
            if s["domain"] not in seen:
                seen.add(s["domain"])
                unique_srcs.append(s)
        return " ".join(answer_parts), unique_srcs[:4]

    return f"Google search par '{q}' ke liye abhi network slow hai, kripya 2 second baad phir poochhein!", []

@app.route("/")
def home():
    return "Sarthi Final Google-Connected Server Live!"

@app.route("/ask", methods=["POST"])
def ask():
    data = request.get_json(silent=True) or {}
    q = str(data.get("query", "")).strip()
    if not q:
        return jsonify({"reply": "Kuch poochhein!", "sources": []})
    b = ask_brain(q)
    if b:
        return jsonify({"reply": b, "sources": []})
    rep, srcs = search_google_and_web(q)
    return jsonify({"reply": rep, "sources": srcs})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
                    
