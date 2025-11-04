import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_excel("final.xlsx")

months = df["Tháng"]

# --- Biểu đồ cột doanh thu ---
plt.figure(figsize=(12,6))
plt.bar(months, df["Tổng doanh thu (order_total)"], color="skyblue", label="Tổng doanh thu")
plt.bar(months, df["Tổng doanh thu thực tế (pick_total)"], color="gold", label="Doanh thu thực tế nhặt")
plt.xlabel("Tháng")
plt.ylabel("Doanh thu")
plt.title("Doanh thu tổng & thực tế theo tháng")
plt.legend()
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()

# --- Biểu đồ đường cho số lượng đơn ---
plt.figure(figsize=(12,6))
plt.plot(months, df["Số lượng đơn hàng"], marker="o", label="Số đơn hàng")
plt.plot(months, df["Số sản phẩm hàng mát thực tế (q506)"], marker="o", label="Số sản phẩm mát thực tế")
plt.plot(months, df["Số sản phẩm hàng đông lạnh thực tế (q505)"], marker="o", label="Số sản phẩm đông lạnh thực tế")
plt.xlabel("Tháng")
plt.ylabel("Số lượng")
plt.title("Số lượng đơn & sản phẩm theo tháng")
plt.legend()
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()
