from pykrx import stock

df = stock.get_market_ohlcv("20260227", "20260227", "005930")
print(df)

from pykrx import stock

df = stock.get_market_fundamental("20260227", "20260227", "005930")
print(df)

df = stock.get_market_trading_volume_by_date("20210115", "20210122", "005930", on='매도')
print(df.head())

df = stock.get_stock_major_changes("005930")
df.head()