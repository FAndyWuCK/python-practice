import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import urlopen

def post(path, data):
    reply = urlopen("http://127.0.0.1:11434/api/" + path, json.dumps(data).encode("utf-8")).read().decode("utf-8")
    return json.loads(reply)

def score(a, b):
    return sum(x * y for x, y in zip(a, b))

with open("notes.txt", encoding="utf-8") as f:
    lines = f.read().splitlines()
vectors = post("embed", {"model": "bge-m3", "input": lines})["embeddings"]

# 跟 search.py 一樣：找筆記，再請模型回答
def ask(question):
    q = post("embed", {"model": "bge-m3", "input": question})["embeddings"][0]
    results = []
    for line, v in zip(lines, vectors):
        results.append((score(q, v), line))
    results.sort(reverse=True)

    picked = ""
    for s, line in results[:5]:
        if s >= 0.45:
            picked = picked + line + "\n"

    if picked == "":
        return "不知道。"
    prompt = "只根據以下筆記回答，筆記沒有就說不知道。請用台灣繁體中文。只用和問題直接相關的筆記，不要列出其他情況的步驟。\n筆記：" + picked + "\n問題：" + question
    return post("generate", {"model": "qwen3:8b", "prompt": prompt, "stream": False, "think": False})["response"]

class Handler(BaseHTTPRequestHandler):
    # 瀏覽器打開網址時：送出網頁
    def do_GET(self):
        with open("index.html", "rb") as f:
            self.reply("text/html", f.read())

    # 按下按鈕時：收問題，回答案
    def do_POST(self):
        size = int(self.headers["Content-Length"])
        data = json.loads(self.rfile.read(size))
        answer = ask(data["question"])
        self.reply("application/json", json.dumps({"answer": answer}).encode("utf-8"))

    def reply(self, kind, body):
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

print("打開瀏覽器：http://127.0.0.1:8000 （按 Ctrl+C 結束）")
ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
