import json
from urllib.request import urlopen

def post(path, data):
    reply = urlopen("http://localhost:11434/api/" + path, json.dumps(data).encode("utf-8")).read().decode("utf-8")
    return json.loads(reply)

def embed(text):
    return post("embed", {"model": "bge-m3", "input": text})["embeddings"][0]

def score(a, b):
    return sum(x * y for x, y in zip(a, b))

old = "只根據以下筆記回答，筆記沒有就說不知道。請用台灣繁體中文。"
new = old + "只用和問題直接相關的筆記，不要列出其他情況的步驟。"

questions = [
    "手機掉到水裡可以拿起來充電嗎?",
    "客戶電腦現在沒有顯示該怎麼辦?",
    "客戶手機沒有反應了怎麼辦?",
    "我要怎麼知道這支手機是甚麼?",
    "客戶描述手機畫面偶爾會抖動怎麼辦?",
    "客戶描述手機會異常發燙怎麼辦",
    "更換手機螢幕需要注意甚麼",
    "今天天氣怎麼樣",
    "附近車站在哪裡?",
    "客戶的PS5打不開怎麼辦",
]

with open("notes.txt", encoding="utf-8-sig") as f:
    lines = [line for line in f.read().splitlines() if line.strip()]
vectors = [embed(line) for line in lines]

for question in questions:
    q = embed(question)
    results = []
    for line, v in zip(lines, vectors):
        results.append((score(q, v), line))
    results.sort(reverse=True)

    picked = ""
    for s, line in results[:5]:
        if s >= 0.45:
            picked = picked + line + "\n"

    print("=" * 30)
    print("問題：" + question)
    for name, rule in [("舊", old), ("新", new)]:
        if picked == "":
            answer = "不知道。"
        else:
            prompt = rule + "\n筆記：" + picked + "\n問題：" + question
            answer = post("generate", {"model": "qwen3:8b", "prompt": prompt, "stream": False, "think": False})["response"]
        print("--- " + name + "提示詞 ---")
        print(answer)
