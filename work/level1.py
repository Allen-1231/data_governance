import re
from datetime import date

import pandas as pd

# ----- 讀取 CSV 檔 ----- #
# dtype=str: 全部當字串
# keep_default_na=False: 不要自動判斷空值，會照原樣讀成字串，這樣才看得到原始樣子
# 因為 pandas 預設會把空格、NA、N/A、null、NaN、None 當成缺失值 NaN
df = pd.read_csv("level1/crm_members.csv", dtype=str,
                 keep_default_na=False, encoding="utf-8-sig")
raw_count = len(df)

# ----- 移除完全相同的重複列 ----- #
df = df.drop_duplicates()

# ----- 空值數與空值率 ----- #
# df.apply(lambda col: ...): 讓每一欄位分別跑一次 lambda 函式
# .eq(""): 每格判斷是否為空字串, 回傳布林值。再用 sum 加總 (True 為 1)
empty = df.apply(lambda col: col.str.strip().eq("").sum())  # 去掉前後空白後是空字串就算空值
# 相當於：
# def count_empty(col):
#     return col.str.strip().eq("").sum()

# empty = df.apply(count_empty)

rate = (empty / len(df) * 100).round(1)
print(pd.DataFrame({"空值數": empty, "空值率(%)": rate}))

# ----- 印出分類欄位的各原始值與出現次數 ----- #
for col in ["gender", "city", "member_level"]:
    print(f"\n[{col}]")
    print(df[col].value_counts().to_string())


# ----- 格式檢查函式 ----- #
def is_valid_email(s):                       # STD-02
    return re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", s.strip().lower()) is not None

def is_valid_phone(s):                       # STD-01
    digits = re.sub(r"[^0-9]", "", s)
    if digits.startswith("886"):
        digits = "0" + digits[3:]
    return re.fullmatch(r"09[0-9]{8}", digits) is not None

def parse_date(s):                           # STD-03，解析失敗回傳 None
    s = s.strip()
    patterns = [
        r"(\d{4})/(\d{1,2})/(\d{1,2})",
        r"(\d{4})-(\d{1,2})-(\d{1,2})",
        r"(\d{4})(\d{2})(\d{2})",
        r"(\d{3})/(\d{1,2})/(\d{1,2})",      # 民國
        r"(\d{3})\.(\d{1,2})\.(\d{1,2})",    # 民國
    ]
    for p in patterns:
        m = re.fullmatch(p, s)
        if m:
            y, mon, d = map(int, m.groups())
            if len(m.group(1)) == 3:
                y += 1911
            try:
                return date(y, mon, d)
            except ValueError:               # 例如 2 月 30 日
                return None
    return None

def count_invalid(col, check):
    values = df[col][df[col].str.strip() != ""]     # 只檢查「有值」的
    return sum(not check(v) for v in values)

print(f"\nQ1 原始筆數：{raw_count}")
print(f"Q2 重複列數：{raw_count - len(df)}")
print(f"Q3 Email 無效：{count_invalid("email", is_valid_email)}")
print(f"Q4 手機無效：{count_invalid("phone", is_valid_phone)}")
print(f"Q5 生日無效：{count_invalid("birthday", parse_date)}")

export_date = date(2026, 11, 30)
join = df["join_date"].map(parse_date)
late = sum(d is not None and d > export_date for d in join)
print(f"Q6 入會日晚於匯出日：{late}")