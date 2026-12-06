import os

# 數檔案裡有幾筆「問題：」；檔案不存在就當 0 筆
def count(name):
    if not os.path.exists(name):
        return 0
    with open(name, encoding="utf-8") as f:
        text = f.read()
    return text.count("問題：")

solved = count("solved.txt")
pending = count("pending.txt")
total = solved + pending

print("有解決：", solved, "筆")
print("沒解決：", pending, "筆")
if total == 0:
    print("還沒有紀錄，算不出解決率")
else:
    print("解決率：", round(solved / total * 100), "%（共", total, "筆）")
if total < 10:
    print("提醒：不到 10 筆，樣本太少，只能說「自測 N 題、解決 X 題」，不要當百分比用")
