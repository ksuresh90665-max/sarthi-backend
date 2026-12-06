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
    def __init__(self, vocab_size, embed_dim, hidden_dim, output_dim):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim)
        self.fc1 = nn.Linear(embed_dim * 12, hidden_dim)
        self.relu = nn.ReLU()
        self.fc2 = nn.Linear(hidden_dim, output_dim)

    def forward(self, x):
        embedded = self.embedding(x).view(x.size(0), -1)
        out = self.relu(self.fc1(embedded))
        return self.fc2(out)

checkpoint = torch.load("sarthi_brain.pt", map_location="cpu", weights_only=False)
answers = checkpoint["answers"]
word2idx = checkpoint["word2idx"]
model = SarthiNeuralNet(checkpoint["vocab_size"], 32, 64, len(answers))
model.load_state_dict(checkpoint["model_state"])
model.eval()

# Sirf inhi trained topics par apna brain use karega
KNOWN_TOPICS = {"hello", "hi", "who are you", "tum kaun ho", "firewall", "photosynthesis", "happy prince", "thank you"}

def ask_brain(question):
    q_low = question.lower().strip()
    if not any(topic in q_low for topic in KNOWN_TOPICS):
        return None
    tokens = [word2idx.get(w, 0) for w in q_low.split()[:12]]
    tokens += [0] * (12 - len(tokens))
    inp = torch.tensor([tokens], dtype=torch.long)
    with torch.no_grad():
        pred = torch.argmax(model(inp), dim=1).item()
    return answers[pred]

def search_web(query):
    sources = []
    snippets = []
    headers = {'User-Agent': 'SarthiAI/1.0 (Student Project)'}

    # 1. Wikipedia Search API (Kabhi block nahi hota, bilkul sateek jawab deta hai)
    try:
        w_url = "https://wikipedia.org"
        w_params = {"action": "query", "list": "search", "srsearch": query, "format": "json", "srlimit": 2}
        w_res = requests.get(w_url, params=w_params, headers=headers, timeout=6).json()
        for item in w_res.get("query", {}).get("search", []):
            clean_snip = BeautifulSoup(item["snippet"], "html.parser").get_text()
            snippets.append(clean_snip + ".")
        if snippets:
            sources.append({"domain": "wikipedia.org", "icon": "https://google.com"})
    except Exception:
        pass

    # 2. DuckDuckGo Web Search
    try:
        d_url = f"https://duckduckgo.com{query}"
        d_res = requests.get(d_url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=6)
        soup = BeautifulSoup(d_res.text, 'html.parser')
        for item in soup.select('.result')[:3]:
            link_tag = item.select_one('.result__url')
            snip_tag = item.select_one('.result__snippet')
            if link_tag and snip_tag:
                domain = link_tag.text.strip().split('/')[0]
                if not domain.startswith('http'):
                    sources.append({"domain": domain, "icon": f"https://google.com{domain}&sz=64"})
                    if len(snippets) < 2:
                        snippets.append(snip_tag.text.strip())
    except Exception:
        pass

    if snippets:
        return " ".join(snippets[:2]), sources[:4]
    return f"Mujhe '{query}' ke baare mein abhi internet se poori jankari nahi mili, kripya thoda alag tarah se poochhein.", []

@app.route('/')
def home():
    return "Sarthi AI Server v2 is Live!"

@app.route('/ask', methods=['POST'])
def ask_sarthi():
    data = request.json
    query = data.get('query', '').strip()
    if not query:
        return jsonify({"reply": "Kripya kuch poochhein!", "sources": []})

    brain_ans = ask_brain(query)
    if brain_ans:
        return jsonify({"reply": brain_ans, "sources": []})

    reply, sources = search_web(query)
    return jsonify({"reply": reply, "sources": sources})

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)
    
