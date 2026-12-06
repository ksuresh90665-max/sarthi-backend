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

def ask_brain(question):
    tokens = [word2idx.get(w, 0) for w in question.lower().split()[:12]]
    tokens += [0] * (12 - len(tokens))
    inp = torch.tensor([tokens], dtype=torch.long)
    with torch.no_grad():
        logits = model(inp)
        conf = torch.softmax(logits, dim=1).max().item()
        pred = torch.argmax(logits, dim=1).item()
    return answers[pred], conf

@app.route('/')
def home():
    return "Sarthi Independent AI Server is Live!"

@app.route('/ask', methods=['POST'])
def ask_sarthi():
    data = request.json
    query = data.get('query', '').strip()
    if not query:
        return jsonify({"reply": "Kripya kuch poochhein!", "sources": []})

    brain_reply, confidence = ask_brain(query)
    if confidence > 0.65:
        return jsonify({"reply": brain_reply, "sources": []})

    sources = []
    snippets = []
    try:
        url = f"https://duckduckgo.com{query}"
        headers = {'User-Agent': 'Mozilla/5.0'}
        res = requests.get(url, headers=headers, timeout=6)
        soup = BeautifulSoup(res.text, 'html.parser')
        for item in soup.select('.result')[:4]:
            link_tag = item.select_one('.result__url')
            snip_tag = item.select_one('.result__snippet')
            if link_tag and snip_tag:
                domain = link_tag.text.strip().split('/')[0]
                if not domain.startswith('http'):
                    sources.append({"domain": domain, "icon": f"https://google.com{domain}&sz=64"})
                    snippets.append(snip_tag.text.strip())
    except Exception:
        pass

    reply = " ".join(snippets[:2]) if snippets else brain_reply
    return jsonify({"reply": reply, "sources": sources[:4]})

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)
  
