"""Your playground. Start with the first question, then add your own."""
from analysis import read_sales
from store import initialize

initialize()
sales = read_sales()
print("Number of orders:", sales.receipt.nunique())
print("Top dishes by portions:")
print(sales.groupby("dish").quantity.sum().sort_values(ascending=False))
# Write your own code below this line.
