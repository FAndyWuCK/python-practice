import json
from urllib.request import urlopen
url = "http://localhost:11434/api/generate"
question = input("請輸入問題：")
data = {"model": "qwen3:8b", "prompt": question + "用50字內的繁體中文回答", "stream": False, "think": False}
text = urlopen(url, json.dumps(data).encode("utf-8")).read().decode("utf-8")
result = json.loads(text)
print(result["response"])