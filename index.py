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
        ORDER BY c.skupina
    """
    return pd.read_sql(sql, engine)

# --- Hàm truy vấn Uctenka ---
def query_uctenka(payment_numbers, datum_nos, cash_nos):
    result_rows = []
    for ic, datum, pok in zip(payment_numbers, datum_nos, cash_nos):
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
            ORDER BY c.skupina
        """
        sub_df = pd.read_sql(sql, engine)
        result_rows.append(sub_df)

    if result_rows:
        return pd.concat(result_rows).groupby("skupina", as_index=False).sum()
    return pd.DataFrame(columns=["skupina", "tong_tien", "tong_soluong"])

# --- Duyệt từng dòng Faktura/Uctenka ---
all_skupina = set()
all_results = []

for idx, row in df.iterrows():
    payment_numbers = str(row["payment_numbers"]).split(",")
    datum_nos = str(row["datum_nos"]).split(",")
    cash_nos = str(row["cash_nos"]).split(",")

    if any("1251" in x for x in payment_numbers):
        result_df = query_faktura(payment_numbers)
    else:
        result_df = query_uctenka(payment_numbers, datum_nos, cash_nos)

    for s in result_df["skupina"].unique():
        all_skupina.add(s)

    all_results.append(result_df.set_index("skupina")[["tong_tien", "tong_soluong"]].to_dict(orient="index"))

# --- Thêm các cột sXXX và qXXX ---
for s in sorted(all_skupina):
    df[f"s{s}"] = [r.get(s, {}).get("tong_tien", 0) if r else 0 for r in all_results]
    df[f"q{s}"] = [r.get(s, {}).get("tong_soluong", 0) if r else 0 for r in all_results]

# --- Tạo cột sSum và qSum ---
s_cols = [f"s{s}" for s in sorted(all_skupina)]
q_cols = [f"q{s}" for s in sorted(all_skupina)]

df["sSum"] = df[s_cols].sum(axis=1)
df["qSum"] = df[q_cols].sum(axis=1)

# --- Thống kê theo từng order_id ---
all_skupina_order = set()
order_results = []

for idx, row in df.iterrows():
    order_id = row["order_id"]
    sql = f"""
        SELECT  
            c.skupina,  
            SUM(p.quantity * price) AS tong_tien_dat,  
            COUNT(DISTINCT p.kod_zbozi) AS tong_soluong_dat
        FROM [TDE Web].[dbo].[orderproduct] p 
        LEFT JOIN [TDF Database].[dbo].[CENIK] c ON c.kod_zbozi = p.kod_zbozi
        WHERE order_id = '{order_id}' and  isnull(c.skupina, '') <> ''
        GROUP BY c.skupina
    """
    sub_df = pd.read_sql(sql, engine)
    for s in sub_df["skupina"].unique():
        all_skupina_order.add(s)
    order_results.append(sub_df.set_index("skupina")[["tong_tien_dat","tong_soluong_dat"]].to_dict(orient="index"))

# --- Thêm các cột ssXXX và qqXXX ---
for s in sorted(all_skupina_order):
    df[f"ss{s}"] = [r.get(s, {}).get("tong_tien_dat", 0) if r else 0 for r in order_results]
    df[f"qq{s}"] = [r.get(s, {}).get("tong_soluong_dat", 0) if r else 0 for r in order_results]

# --- Tạo cột ssSum và qqSum ---
ss_cols = [f"ss{s}" for s in sorted(all_skupina_order)]
qq_cols = [f"qq{s}" for s in sorted(all_skupina_order)]
df["ssSum"] = df[ss_cols].sum(axis=1)
df["qqSum"] = df[qq_cols].sum(axis=1)

# --- Xuất file Excel ---
df.to_excel("1_with_all_skupina.xlsx", index=False)
print("✅ Xuất xong file 1_with_all_skupina.xlsx")
