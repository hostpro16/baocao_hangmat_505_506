import pyodbc
import pandas as pd
import os
import urllib.parse
from sqlalchemy import create_engine
from dotenv import load_dotenv

# --- Load SQL config ---
load_dotenv()
server = os.getenv('server')
database = os.getenv('database')
name = os.getenv('name')
password = os.getenv('password')

params = urllib.parse.quote_plus(
    f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};DATABASE={database};UID={name};PWD={password}'
)
engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")

# --- Đọc file Excel ---
df = pd.read_excel("1.xlsx")

# --- Hàm truy vấn Faktura ---
def query_faktura(payment_list):
    sql = f"""
        SELECT 
            c.skupina, 
            SUM(p.cena * (1 + p.dph / 100.0)) AS tong_tien,
            COUNT(DISTINCT p.kod_zbozi) AS tong_soluong
        FROM [TDFaktury].[dbo].[FakVydPol] p
        LEFT JOIN [TDF Database].[dbo].[CENIK] c ON p.kod_zbozi = c.kod_zbozi
        WHERE p.faktura IN ({','.join([f"'{x}'" for x in payment_list])})
          AND p.kod_zbozi NOT IN ('ZAOK   ','0990008','')
        GROUP BY c.skupina
    """
    return pd.read_sql(sql, engine)

# --- Hàm truy vấn Uctenka ---
def query_uctenka(ic, datum, pok):
    datum_fmt = datum.replace("-", "").strip()
    sql = f"""
        SELECT 
            c.skupina, 
            SUM(p.mnozstvi * p.pc) AS tong_tien,
            COUNT(DISTINCT p.kod_zbozi) AS tong_soluong
        FROM [TDFaktury].[dbo].[ArchivPol] p
        LEFT JOIN [TDF Database].[dbo].[CENIK] c ON p.kod_zbozi = c.kod_zbozi
        WHERE p.archiv_id IN (
            SELECT id FROM [TDFaktury].[dbo].[Archiv]
            WHERE datum = '{datum_fmt}' AND pok = '{pok}' AND ic = '{ic}'
        )
        AND p.kod_zbozi NOT IN ('ZAOK   ','0990008')
        GROUP BY c.skupina
    """
    return pd.read_sql(sql, engine)

# --- Map skupina: 505 giữ nguyên, tất cả nhóm khác → 506 ---
def map_skupina(df_in):
    df_copy = df_in.copy()
    df_copy["skupina"] = df_copy["skupina"].apply(lambda x: "505" if x=="505" else "506")
    df_grouped = df_copy.groupby("skupina", as_index=False).sum()
    return df_grouped

# --- Duyệt từng dòng và xử lý Faktura/Uctenka mix ---
all_results = []

for idx, row in df.iterrows():
    payment_numbers = str(row["payment_numbers"]).split(",")
    datum_nos = str(row["datum_nos"]).split(",")
    cash_nos = str(row["cash_nos"]).split(",")

    faktura_list = []
    uctenka_list = []

    for i, pnum in enumerate(payment_numbers):
        pnum = pnum.strip()
        if pnum.startswith("1251"):
            faktura_list.append(pnum)
        elif len(pnum) < 4:
            if i < len(datum_nos) and i < len(cash_nos):
                uctenka_list.append((pnum, datum_nos[i].strip(), cash_nos[i].strip()))

    all_parts = []

    if faktura_list:
        fak_df = query_faktura(faktura_list)
        all_parts.append(fak_df)

    if uctenka_list:
        for (ic, datum, cash) in uctenka_list:
            uct_df = query_uctenka(ic, datum, cash)
            all_parts.append(uct_df)

    if all_parts:
        temp_df = pd.concat(all_parts, ignore_index=True)
        result_df = map_skupina(temp_df)
    else:
        result_df = pd.DataFrame(columns=["skupina","tong_tien","tong_soluong"])

    # Lưu kết quả cho dòng này
    all_results.append(result_df.set_index("skupina")[["tong_tien","tong_soluong"]].to_dict(orient="index"))

# --- Thêm cột sXXX và qXXX ---
for s in ["505","506"]:
    df[f"s{s}"] = [r.get(s, {}).get("tong_tien",0) if r else 0 for r in all_results]
    df[f"q{s}"] = [r.get(s, {}).get("tong_soluong",0) if r else 0 for r in all_results]

# --- Tạo cột sSum và qSum ---
df["sSum"] = df[["s505","s506"]].sum(axis=1)
df["qSum"] = df[["q505","q506"]].sum(axis=1)

# --- Thống kê theo từng order_id ---
all_order_results = []

for idx, row in df.iterrows():
    order_id = row["order_id"]
    sql = f"""
        SELECT  
            c.skupina,  
            SUM(p.quantity * price) AS tong_tien_dat,  
            COUNT(DISTINCT p.kod_zbozi) AS tong_soluong_dat
        FROM [TDE Web].[dbo].[orderproduct] p 
        LEFT JOIN [TDF Database].[dbo].[CENIK] c ON c.kod_zbozi = p.kod_zbozi
        WHERE order_id = '{order_id}' AND ISNULL(c.skupina,'') <> ''
        GROUP BY c.skupina
    """
    sub_df = pd.read_sql(sql, engine)
    if not sub_df.empty:
        sub_df = map_skupina(sub_df)
    else:
        sub_df = pd.DataFrame(columns=["skupina","tong_tien_dat","tong_soluong_dat"])
    all_order_results.append(sub_df.set_index("skupina")[["tong_tien_dat","tong_soluong_dat"]].to_dict(orient="index"))

# --- Thêm cột ssXXX và qqXXX ---
for s in ["505","506"]:
    df[f"ss{s}"] = [r.get(s, {}).get("tong_tien_dat",0) if r else 0 for r in all_order_results]
    df[f"qq{s}"] = [r.get(s, {}).get("tong_soluong_dat",0) if r else 0 for r in all_order_results]

# --- Tạo cột ssSum và qqSum ---
df["ssSum"] = df[["ss505","ss506"]].sum(axis=1)
df["qqSum"] = df[["qq505","qq506"]].sum(axis=1)

# --- Xuất Excel ---
df.to_excel("1_with_505_506.xlsx", index=False)
print("✅ Xuất xong file 1_with_505_506.xlsx")
