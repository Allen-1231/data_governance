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

# ----- 列出 gender, city, member_level 的各原始值與出現次數 ----- #
for col in ["gender", "city", "member_level"]:
    print(f"\n[{col}]")
    print(df[col].value_counts().to_string())  # value_counts() 統計每種值出現幾次，由多到少排序
    # to_string() 把結果轉成純文字 str

# ----- 格式檢查函式 ----- #
def is_valid_email(s):                       # STD-02
    return re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", s.strip().lower()) is not None

def is_valid_phone(s):                       # STD-01
    digits = re.sub(r"[^0-9]", "", s)
    if digits.startswith("886"):
        digits = "0" + digits[3:]
    # re.fullmatch(規則, 要檢查的字串), 符合規則則回傳 Match 物件, 否則回傳 None, 以 is not None 來使得回傳 True / False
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

# 印出問題範例
# Email 格式不符範例
def mask_email(s):
    s = s.strip()
    if "@" in s:
        name, _, domain = s.partition("@")
        space = " " if name.endswith(" ") else ""    # 保留中間多餘的空白
        return name[0] + "***" + space + "@" + domain
    return s[0] + "***" + s[s.find("."):]


# 手機號碼格式無效範例
def mask_phone(s):
    return s[:4] + re.sub(r"\d", "*", s[4:])


# 生日格式無效範例
def mask_birthday(s):
    return re.sub(r"^\d+", "****", s)


# 印出某欄中無效的資料 (遮罩後)
def show_invalid(title, col, check, mask):
    print(f"\n{title}：")
    for v in df[col]:
        if v.strip() and not check(v):
            print(mask(v))


show_invalid("無效 Email", "email", is_valid_email, mask_email)
show_invalid("無效手機", "phone", is_valid_phone, mask_phone)
show_invalid("無效生日", "birthday", parse_date, mask_birthday)

print("\n入會日晚於匯出日：")
for v in df["join_date"]:
    d = parse_date(v)
    if d and d > export_date:
        print(v)

# ====== 標準化與去重 ====== #

# ----- 標準化函式：回傳乾淨的值，無效回傳 "" ----- #
def clean_phone(s):                          # STD-01
    digits = re.sub(r"[^0-9]", "", s)
    if digits.startswith("886"):
        digits = "0" + digits[3:]
    return digits if re.fullmatch(r"09[0-9]{8}", digits) else ""

def clean_email(s):                          # STD-02
    s = s.strip().lower()
    return s if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", s) else ""

def clean_date(s):                           # STD-03，輸出 YYYY-MM-DD
    d = parse_date(s)
    return d.isoformat() if d else ""

# ----- 對照表（key 一律用小寫去比對） ----- #
GENDER_MAP = {"m": "M", "男": "M", "1": "M", "male": "M",
              "f": "F", "女": "F", "2": "F", "female": "F"}       # STD-04
CITY_MAP = {"台北": "臺北市", "台北市": "臺北市", "臺北市": "臺北市", "taipei": "臺北市", "tpe": "臺北市",
            "新北": "新北市", "新北市": "新北市", "new taipei": "新北市",
            "桃園": "桃園市", "桃園市": "桃園市", "taoyuan": "桃園市",
            "台中": "臺中市", "台中市": "臺中市", "臺中市": "臺中市", "taichung": "臺中市",
            "台南": "臺南市", "台南市": "臺南市", "臺南市": "臺南市", "tainan": "臺南市",
            "高雄": "高雄市", "高雄市": "高雄市", "kaohsiung": "高雄市"}  # STD-05
LEVEL_MAP = {"一般": "一般", "銀卡": "銀卡", "silver": "銀卡",
             "金卡": "金卡", "gold": "金卡"}

def clean_gender(s):
    return GENDER_MAP.get(s.strip().lower(), "U")

def clean_city(s):
    s = s.strip().lower()
    return CITY_MAP.get(s, "未知") if s else "未知"

def clean_level(s):
    return LEVEL_MAP.get(s.strip().lower(), "")

# ----- 套用到每個欄位，產生乾淨的表 ----- #
clean = df.copy()
clean["gender"] = df["gender"].map(clean_gender)
clean["birthday"] = df["birthday"].map(clean_date)
clean["phone"] = df["phone"].map(clean_phone)
clean["email"] = df["email"].map(clean_email)
clean["city"] = df["city"].map(clean_city)
clean["join_date"] = df["join_date"].map(clean_date)
clean["member_level"] = df["member_level"].map(clean_level)

# ----- 去重：同一人重複註冊 ----- #
# 鍵：有效手機優先，否則有效 Email，兩者都沒有就用 member_id（保證不會被去重）
def dedup_key(row):
    if row["phone"]:
        return "P:" + row["phone"]
    if row["email"]:
        return "E:" + row["email"]
    return "ID:" + row["member_id"]

clean["dedup_key"] = clean.apply(dedup_key, axis=1)
# 排序：join_date 最早在前，同日 member_id 小的在前；再每個鍵只留第一筆
clean = clean.sort_values(["join_date", "member_id"])
clean = clean.drop_duplicates(subset="dedup_key", keep="first")
clean = clean.drop(columns="dedup_key").sort_values("member_id")

print(f"\nQ7 標準化與去重後會員數：{len(clean)}")
print(f"Q8 臺北市會員數：{(clean['city'] == '臺北市').sum()}")

clean.to_csv("work/members_clean.csv", index=False, encoding="utf-8-sig")

print(clean["city"].value_counts())