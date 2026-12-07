import dashboard_data as dd

sales = dd.load_sales()
print("Order lines:", len(sales))
k = dd.kpis(sales)
print("Revenue:", f"{k['revenue']:,.0f}")
print("Completed orders:", k["orders"])
print("Short-paid orders:", k["short_paid_orders"], "| missing TZS:", f"{k['short_paid_amount']:,.0f}")
print()
print(dd.revenue_by(sales, "city").to_string(index=False))
print()
print(dd.top_products(sales, by="units", n=3).to_string(index=False))