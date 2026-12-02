jobs = [
    {"name": "AI 應用工程師", "salary": 35000},
    {"name": "資訊專員", "salary": 33000},
    {"name": "行政助理", "salary": 33000},
]
for job in jobs:
    if job["salary"] >= 35000:
        print(job["name"], job["salary"])