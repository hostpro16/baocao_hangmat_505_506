import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import PatternFill, Alignment

# --- Đọc dữ liệu ---
df = pd.read_excel("1_with_505_506.xlsx")

# --- Chuyển cột datum sang datetime ---
df["datum"] = pd.to_datetime(df["datum"], errors="coerce")

# --- Lọc 10 tháng đầu 2025 ---
df = df[(df["datum"].dt.year == 2025) & (df["datum"].dt.month <= 10)]

# --- Thêm cột tháng ---
df["month"] = df["datum"].dt.month

# --- Tổng hợp theo tháng ---
report_rows = []
for m in range(1, 11):
    df_m = df[df["month"] == m]
    if df_m.empty:
        report_rows.append({
            "Tháng": f"{m}.2025",
            "Số lượng đơn hàng": 0,
            "Tổng doanh thu (order_total)": 0,
            "Tổng doanh thu thực tế (pick_total)": 0,
            "Doanh thu hàng mát (ss506)": 0,
            "Doanh thu hàng mát thực tế (s506)": 0,
            "Doanh thu hàng đông lạnh (ss505)": 0,
            "Doanh thu hàng đông lạnh thực tế (s505)": 0,
            "Số sản phẩm hàng mát (qq506)": 0,
            "Số sản phẩm hàng mát thực tế (q506)": 0,
            "Số sản phẩm hàng đông lạnh (qq505)": 0,
            "Số sản phẩm hàng đông lạnh thực tế (q505)": 0
        })
        continue

    report_rows.append({
        "Tháng": f"{m}.2025",
        "Số lượng đơn hàng": len(df_m),
        "Tổng doanh thu (order_total)": df_m["order_total"].sum(),
        "Tổng doanh thu thực tế (pick_total)": df_m["pick_total"].sum(),
        "Doanh thu hàng mát (ss506)": df_m["ss506"].sum(),
        "Doanh thu hàng mát thực tế (s506)": df_m["s506"].sum(),
        "Doanh thu hàng đông lạnh (ss505)": df_m["ss505"].sum(),
        "Doanh thu hàng đông lạnh thực tế (s505)": df_m["s505"].sum(),
        "Số sản phẩm hàng mát (qq506)": df_m["qq506"].sum(),
        "Số sản phẩm hàng mát thực tế (q506)": df_m["q506"].sum(),
        "Số sản phẩm hàng đông lạnh (qq505)": df_m["qq505"].sum(),
        "Số sản phẩm hàng đông lạnh thực tế (q505)": df_m["q505"].sum()
    })

# --- Tạo DataFrame báo cáo ---
report_df = pd.DataFrame(report_rows)

# --- Xuất Excel tạm ---
report_df.to_excel("final.xlsx", index=False)

# --- Mở file bằng openpyxl để tô màu và wrap text ---
wb = load_workbook("final.xlsx")
ws = wb.active

# --- Màu vàng nhạt cho các cột nhặt thực tế ---
yellow_fill = PatternFill(start_color="FFFF99", end_color="FFFF99", fill_type="solid")
highlight_cols = ["Tổng doanh thu thực tế (pick_total)",
                  "Doanh thu hàng mát thực tế (s506)",
                  "Doanh thu hàng đông lạnh thực tế (s505)",
                  "Số sản phẩm hàng mát thực tế (q506)",
                  "Số sản phẩm hàng đông lạnh thực tế (q505)"]

# Lấy chỉ số cột
col_idx = {cell.value: cell.column for cell in ws[1]}

# Tô màu vàng nhạt cho từng cột
for col_name in highlight_cols:
    if col_name in col_idx:
        for row in range(2, ws.max_row + 1):
            ws.cell(row=row, column=col_idx[col_name]).fill = yellow_fill

# --- Wrap text cho header ---
for cell in ws[1]:
    cell.alignment = Alignment(wrapText=True)

# --- Lưu file final ---
wb.save("final.xlsx")
print("✅ Xuất xong file final.xlsx với màu vàng nhạt và wrap text header")
