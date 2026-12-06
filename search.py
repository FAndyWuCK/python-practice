import json
import os
from urllib.request import urlopen

def post(path, data):
    reply = urlopen("http://127.0.0.1:11434/api/" + path, json.dumps(data).encode("utf-8")).read().decode("utf-8")
    return json.loads(reply)

def embed(text):
    return post("embed", {"model": "bge-m3", "input": text})["embeddings"][0]

def score(a, b):
    return sum(x * y for x, y in zip(a, b))

with open("notes.txt", encoding="utf-8") as f:
    lines = f.read().splitlines()

rule = "我們只修手機、筆電、桌機。只有問題明確指出手機（含iPhone等手機型號）、筆電或桌機時，只回覆：可判斷。其他說法，例如只說電腦、設備、機器，都不要猜，只反問：請問是手機、筆電還是桌機？"
vectors = post("embed", {"model": "bge-m3", "input": lines})["embeddings"]

while True:
    question = input("請輸入問題：")
    if question == "":
        break

    if "手機" in question or "筆電" in question or "桌機" in question:
        check = "可判斷"
    else:
        check = post("generate", {"model": "qwen3:8b", "prompt": rule + "\n問題：" + question, "stream": False, "think": False})["response"]

    if "可判斷" not in check:
        if "電腦" in question:
            check = "請問是筆電還是桌機？"
        device = input(check + " ")
        question = question + "（裝置是" + device + "）"

    q = embed(question)

    results = []
    for line, v in zip(lines, vectors):
        results.append((score(q, v), line))

    results.sort(reverse=True)

    picked = ""
    for s, line in results[:5]:
        if s >= 0.45:
            print(round(s, 2), line)
            picked = picked + line + "\n"

    if picked == "":
        answer = "不知道。"
        print(answer)
    else:
        prompt = "只根據以下筆記回答，筆記沒有就說不知道。請用台灣繁體中文。只用和問題直接相關的筆記，不要列出其他情況的步驟。\n筆記：" + picked + "\n問題：" + question
        answer = post("generate", {"model": "qwen3:8b", "prompt": prompt, "stream": False, "think": False})["response"]
        print(answer)

    ok = input("這樣有解決嗎？(y/n) ")
    if ok == "n":
        os.makedirs("logs", exist_ok=True)
        with open("logs/pending.txt", "a", encoding="utf-8") as f:
            f.write("問題：" + question + "\n回答：" + answer + "\n\n")
