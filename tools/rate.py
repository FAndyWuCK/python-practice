import os
import sys

# 在專案資料夾裡執行：
# 用法：python tools/rate.py            讀 logs/ 裡的 solved.txt、pending.txt、unknown.txt
#      python tools/rate.py _第1、2輪    讀 logs/ 裡的 solved_第1、2輪.txt 等舊紀錄

suffix = ""
if len(sys.argv) > 1:
    suffix = sys.argv[1]

# 讀一個紀錄檔，每一筆（用空白行分開）轉成 (問題, 回答)；檔案不存在就當 0 筆
def read_records(name):
    path = "logs/" + name + suffix + ".txt"
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        text = f.read()
    records = []
    for block in text.split("\n\n"):
        if "問題：" in block:
            q = block.split("回答：")[0]
            a = block.split("回答：")[1] if "回答：" in block else ""
            records.append((q, a))
    return records

solved = read_records("solved")
pending = read_records("pending")
unknown = read_records("unknown")

# 回答是「不知道」的，不算答對也不算答錯，另外用 unknown 統計
# （不管使用者按了有還是沒有，都一樣處理，避免同一題被算兩次）
solved = [r for r in solved if "不知道" not in r[1]]
real_pending = [r for r in pending if "不知道" not in r[1]]

answered = len(solved) + len(real_pending)
total = answered + len(unknown)

print("有解決：", len(solved), "筆")
print("沒解決（不含不知道）：", len(real_pending), "筆")
print("不知道：", len(unknown), "筆")

if answered == 0:
    print("還沒有回答出來的紀錄，算不出解決率")
else:
    rate = round(len(solved) / answered * 100)
    print("解決率：", rate, "%（回答出來的", answered, "題中解決", len(solved), "題）")
    if rate < 70:
        print("警告：解決率低於 70%，去看 logs/pending.txt 找原因")

if total > 0:
    unknown_rate = round(len(unknown) / total * 100)
    print("不知道比例：", unknown_rate, "%（共", total, "題）")
    if unknown_rate > 30:
        print("警告：不知道比例超過 30%，去看 logs/unknown.txt，補進 notes.txt")

if total < 10:
    print("提醒：不到 10 筆，樣本太少，只能說「自測 N 題、解決 X 題」，不要當百分比用")
