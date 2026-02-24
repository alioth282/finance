from pykrx import stock
import matplotlib.pyplot as plt

# 특정 날짜 기준 코스피 상장 종목코드 리스트 (티커 반환)
tickers = stock.get_market_ticker_list("20240520", market="KOSPI")

# 티커를 종목명으로 변환
name = stock.get_market_ticker_name("005930")
#print(name)  # 삼성전자

# 시작일, 종료일, 티커 지정:날짜  시가      고가      저가      종가      거래량       등락률
df = stock.get_market_ohlcv("20260101", "20260211", "005380")
print(df.head())

# 특정 종목의 일자별: 날짜  BPS    PER   PBR   EPS   DIV(배당수익률)   DPS(주당배당금)
df_fundamental = stock.get_market_fundamental("20260101", "20260211", "005380")
print(df_fundamental)
# 시장 전체의 밸류에이션 지표 비교 (특정 날짜 기준):티커    BPS    PER   PBR    EPS   DIV   DPS
#df_all = stock.get_market_fundamental_by_ticker("20260211", market="KOSPI")
#print(df_all.head())

# plt.plot(df.index, df['종가'])
# plt.show()

# 특정 기간 동안 투자자별 순매수량 조회: 종목명 매도거래량 매수거래량 순매수거래량 매도거래대금 매수거래대금 순매수거래대금
#df_investor = stock.get_market_net_purchases_of_equities_by_ticker("20240501", "20240520", "KOSPI")
#print(df_investor)

# 특정 종목에 대해 투자자별로 얼마나 샀는지 확인  : 값이 이상
#df_detail = stock.get_market_trading_value_by_date("20260101", "20260212", "187660")
#print(df_detail)