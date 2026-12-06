from flask import Flask, request, jsonify
from flask_cors import CORS
import torch
import torch.nn as nn
import requests
from bs4 import BeautifulSoup
import os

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
ans = cp["answers"]
w2i = cp["word2idx"]
model = SarthiNeuralNet(cp["vocab_size"], 32, 64, len(ans))
model.load_state_dict(cp["model_state"])
model.eval()

TOPICS = {"hello", "hi", "who are you", "tum kaun ho", "firewall", "photosynthesis", "happy prince", "thank you"}

def ask_brain(q):
    ql = q.lower().strip()
    if not any(t in ql for t in TOPICS):
        return None
    tok = [w2i.get(w, 0) for w in ql.split()[:12]] + [0] * 12
    with torch.no_grad():
        pred = torch.argmax(model(torch.tensor([tok[:12]])), dim=1).item()
    return ans[pred]

def search_web(q):
    srcs = []
    snips = []
    try:
        r = requests.get(
            "https://wikipedia.org",
            params={"action": "query", "list": "search", "srsearch": q, "format": "json", "srlimit": 2},
            headers={"User-Agent": "SarthiAI/1.0"},
            timeout=6
        ).json()
        for it in r.get("query", {}).get("search", []):
            snips.append(BeautifulSoup(it["snippet"], "html.parser").get_text() + ".")
        if snips:
            srcs.append({"domain": "wikipedia.org", "icon": "https://google.com"})
    except Exception:
        pass

    try:
        r = requests.get(f"https://duckduckgo.com{q}", headers={"User-Agent": "Mozilla/5.0"}, timeout=6)
        for it in BeautifulSoup(r.text, "html.parser").select(".result")[:3]:
            lt = it.select_one(".result__url")
            st = it.select_one(".result__snippet")
            if lt and st:
                dom = lt.text.strip().split("/")[0]
                if not dom.startswith("http"):
                    srcs.append({"domain": dom, "icon": f"https://google.com{dom}&sz=64"})
                    if len(snips) < 2:
                        snips.append(st.text.strip())
    except Exception:
        pass

    if snips:
        return " ".join(snips[:2]), srcs[:4]
    return f"'{q}' ke baare mein abhi poori jankari nahi mili.", []

@app.route("/")
def home():
    return "Sarthi v3 Live"

@app.route("/ask", methods=["POST"])
def ask():
    data = request.get_json(silent=True) or {}
    q = str(data.get("query", "")).strip()
    if not q:
        return jsonify({"reply": "Kuch poochhein!", "sources": []})
    b = ask_brain(q)
    if b:
        return jsonify({"reply": b, "sources": []})
    rep, srcs = search_web(q)
    return jsonify({"reply": rep, "sources": srcs})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
 
