import json
from urllib.request import urlopen

url = "http://localhost:11434/api/generate"
question = input("請輸入問題：")
with open("notes.txt",encoding="utf-8") as f:
    notes = f.read()
data = {"model": "qwen3:8b", "prompt":"只根據以下筆記回答，筆記沒有就說不知道。\n筆記：" + notes + "\n問題：" + question, "stream": False, "think": False}

text = urlopen(url, json.dumps(data).encode("utf-8")).read().decode("utf-8")
result = json.loads(text)

keyword = input("請輸入關鍵字（例如 手機）：")
picked = ""
for line in notes.splitlines():
    if keyword in line:
        picked = picked + line + "\n"
print("找到的筆記：\n" + picked)

print(result["response"])