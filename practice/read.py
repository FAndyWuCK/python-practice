import json
text = '[{"name": "資訊專員", "salary": 33000}, {"name": "AI 助理", "salary": 36000}]'
jobs = json.loads(text)
print(text[0])
print(jobs[0])