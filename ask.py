import json
from urllib.request import urlopen

url = "http://localhost:11434/api/generate"
question = input("請輸入問題：")
with open("notes.txt",encoding="utf-8") as f:
    notes = f.read()
data = {"model": "qwen3:8b", "prompt":"只根據以下筆記回答，筆記沒有就說不知道。\n筆記：" + notes + "\n問題：" + question, "stream": False, "think": False}

text = urlopen(url, json.dumps(data).encode("utf-8")).read().decode("utf-8")
result = json.loads(text)
print(result["response"])