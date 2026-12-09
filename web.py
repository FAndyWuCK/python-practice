import json
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import urlopen

class OllamaError(Exception):
    """連不上 Ollama，或 Ollama 回應太慢／格式不對。"""

OLLAMA_TIMEOUT = 120   # 秒；超過就放棄，不讓請求一直卡住

def post(path, data):
    try:
        reply = urlopen("http://127.0.0.1:11434/api/" + path, json.dumps(data).encode("utf-8"), timeout=OLLAMA_TIMEOUT).read().decode("utf-8")
        return json.loads(reply)
    except (OSError, ValueError) as e:   # URLError、逾時、連線被拒都是 OSError
        raise OllamaError(str(e))

def score(a, b):
    return sum(x * y for x, y in zip(a, b))

os.makedirs("logs", exist_ok=True)   # 紀錄檔放這個資料夾，沒有就建立

with open("notes.txt", encoding="utf-8") as f:
    lines = f.read().splitlines()
try:
    vectors = post("embed", {"model": "bge-m3", "input": lines})["embeddings"]
except OllamaError as e:
    raise SystemExit("連不上 Ollama（請先啟動，並確認已 ollama pull bge-m3）：" + str(e))

# 把答不出來的問題記到 unknown.txt
def log_unknown(question):
    with open("logs/unknown.txt", "a", encoding="utf-8") as f:
        f.write("問題：" + question + "\n\n")

# 筆記只適用特定型號（iPhone 12、ASUS ROG 等）時，問題沒提到該型號就不能用
def model_ok(line, question):
    for m in re.findall(r"iPhone ?\d+|ASUS ROG", line):
        if m.lower().replace(" ", "") not in question.lower().replace(" ", ""):
            return False
    return True

# 跟 search.py 一樣：找筆記，再請模型回答
def ask(question):
    q = post("embed", {"model": "bge-m3", "input": question})["embeddings"][0]
    results = []
    for line, v in zip(lines, vectors):
        results.append((score(q, v), line))
    results.sort(reverse=True)

    # 問題有提到裝置時，只留同裝置的筆記，避免把手機的做法套到筆電
    device = ""
    for d in ["手機", "筆電", "桌機"]:
        if d in question:
            device = d

    picked = ""
    for s, line in results[:5]:
        if s >= 0.45:
            if (device == "" or line.startswith(device)) and model_ok(line, question):
                picked = picked + line + "\n"

    if picked == "":
        log_unknown(question)
        return "不知道。", []

    prompt = "只根據以下筆記回答，筆記沒有就說不知道。請用台灣繁體中文。只用和問題直接相關的筆記，不要列出其他情況的步驟。\n筆記：" + picked + "\n問題：" + question
    answer = post("generate", {"model": "qwen3:8b", "prompt": prompt, "stream": False, "think": False})["response"]
    # 防提示注入：回答含「筆記：」，或照抄 2 條以上筆記原文，就當成洩漏，不回傳
    copied = 0
    for ln in picked.splitlines():
        if ln in answer:
            copied = copied + 1
    if "筆記：" in answer or copied >= 2:
        return "不知道。", []

    # 回傳（答案，依據的筆記清單）；模型說不知道時，沒有依據可顯示
    if "不知道" in answer:
        log_unknown(question)
        return answer, []
    return answer, picked.splitlines()

rule = "我們只修手機、筆電、桌機。只有問題明確指出手機（含iPhone等手機型號）、筆電或桌機時，只回覆：可判斷。其他說法，例如只說電腦、設備、機器，都不要猜，只反問：請問是手機、筆電還是桌機？"

# 看不出裝置時，回傳可以點的選項；看得出來就回傳空清單
def need_device(question):
    if "手機" in question or "筆電" in question or "桌機" in question:
        return []
    check = post("generate", {"model": "qwen3:8b", "prompt": rule + "\n問題：" + question, "stream": False, "think": False})["response"]
    if "可判斷" in check:
        return []
    if "電腦" in question:
        return ["筆電", "桌機"]
    return ["手機", "筆電", "桌機"]

class Handler(BaseHTTPRequestHandler):
    # 瀏覽器打開網址時：送出網頁
    def do_GET(self):
        with open("index.html", "rb") as f:
            self.reply("text/html", f.read())

    # 按下按鈕時：收問題，回答案
    def do_POST(self):
        # 請求格式不對（缺標頭、不是 JSON、缺欄位）一律回 400，不讓例外中斷連線
        try:
            size = int(self.headers["Content-Length"])
            data = json.loads(self.rfile.read(size))
            if self.path in ("/solved", "/pending"):
                question, answer = data["question"], data["answer"]
            else:
                question = data["question"]
        except (TypeError, ValueError, KeyError):
            self.reply("application/json", b'{"error": "bad request"}', 400)
            return

        # 按下「有解決」：寫進已解決紀錄
        if self.path == "/solved":
            with open("logs/solved.txt", "a", encoding="utf-8") as f:
                f.write("問題：" + question + "\n回答：" + answer + "\n\n")
            self.reply("application/json", b"{}")
            return

        # 按下「沒有解決」：寫進待審清單
        if self.path == "/pending":
            with open("logs/pending.txt", "a", encoding="utf-8") as f:
                f.write("問題：" + question + "\n回答：" + answer + "\n\n")
            self.reply("application/json", b"{}")
            return

        try:
            if data.get("device"):
                question = question + "（裝置是" + data["device"] + "）"
                choices = []
            else:
                choices = need_device(question)

            if choices:
                result = {"answer": "請問是哪一種裝置？", "choices": choices, "question": question, "sources": []}
            else:
                answer, sources = ask(question)
                result = {"answer": answer, "choices": [], "question": question, "sources": sources}
        except OllamaError:
            # 格式跟正常回覆一樣，網頁不用改就能顯示
            result = {"answer": "目前連不上 Ollama 或回應逾時，請確認 Ollama 已啟動後再試。", "choices": [], "question": question, "sources": []}
            self.reply("application/json", json.dumps(result).encode("utf-8"), 503)
            return
        self.reply("application/json", json.dumps(result).encode("utf-8"))

    def reply(self, kind, body, status=200):
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

# 直接執行 web.py 才啟動伺服器；被別的檔案（例如 eval_suite.py）匯入時不啟動
if __name__ == "__main__":
    print("打開瀏覽器：http://127.0.0.1:8000 （按 Ctrl+C 結束）")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
