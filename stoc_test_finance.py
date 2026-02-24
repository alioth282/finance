"""
FinanceDataReader 라이브러리 사용 가능 데이터 확인
"""

import FinanceDataReader as fdr
from datetime import datetime, timedelta

# 기본 설정
start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
end_date = datetime.now().strftime('%Y-%m-%d')

print("=" * 80)
print("FinanceDataReader 라이브러리 - 주가 관련 데이터 확인")
print("=" * 80)

# 1. 주식 가격 데이터 (OHLCV)
print("\n[1] 주식 가격 데이터 (OHLCV - 시가, 고가, 저가, 종가, 거래량)")
print("-" * 80)
try:
    df_ohlcv = fdr.DataReader('005930', start_date, end_date)  # 삼성전자
    print(f"데이터 형태: {df_ohlcv.shape}")
    print(f"컬럼: {list(df_ohlcv.columns)}")
    print(df_ohlcv.head(3))
except Exception as e:
    print(f"오류: {e}")

""" # 2. 주식 일자별 순매수 현황 (일별 투자자별 매매동향)
print("\n[2] 주식 일자별 순매수 현황 (개인, 외국인, 기관 등)")
print("-" * 80)
try:
    df_net_purchase = fdr.DataReader('005930', start_date, end_date, data_type='naver_purchase')
    print(f"데이터 형태: {df_net_purchase.shape}")
    print(f"컬럼: {list(df_net_purchase.columns)}")
    print(df_net_purchase.head(3))
except Exception as e:
    print(f"오류: {e}") """

# 3. 투자자별 순매수 데이터
print("\n[3] 투자자별 순매수 데이터")
print("-" * 80)
try:
    # 방법 1: get_market_net_purchase_of_equities_by_date
    
    # from FinanceDataReader.data import get_market_net_purchase_of_equities_by_date
    # df_investor = get_market_net_purchase_of_equities_by_date(start_date, end_date)
    print(f"데이터 형태: {df_investor.shape}")
    print(f"컬럼: {list(df_investor.columns)}")
    print(df_investor.head(3))
except Exception as e:
    print(f"오류: {e}")
    
# 4. 한국거래소 시장 정보
print("\n[4] 한국거래소(KRX) 시장 정보")
print("-" * 80)
try:
    df_krx = fdr.StockListing('KRX')
    print(f"데이터 형태: {df_krx.shape}")
    print(f"컬럼: {list(df_krx.columns)}")
    print(df_krx.head(3))
except Exception as e:
    print(f"오류: {e}")

# 5. 코스피 지수
print("\n[5] 코스피 지수 데이터")
print("-" * 80)
try:
    df_kospi = fdr.DataReader('KS11', start_date, end_date)
    print(f"데이터 형태: {df_kospi.shape}")
    print(f"컬럼: {list(df_kospi.columns)}")
    print(df_kospi.head(3))
except Exception as e:
    print(f"오류: {e}")

# 6. 환율 데이터 (USD/KRW)
print("\n[6] 환율 데이터 (USD/KRW)")
print("-" * 80)
try:
    df_usd_krw = fdr.DataReader('USD/KRW', start_date, end_date)
    print(f"데이터 형태: {df_usd_krw.shape}")
    print(f"컬럼: {list(df_usd_krw.columns)}")
    print(df_usd_krw.head(3))
except Exception as e:
    print(f"오류: {e}")

# 7. 국채 수익률
print("\n[7] 국채 수익률")
print("-" * 80)
try:
    df_bond = fdr.DataReader('KR3YT=RR', start_date, end_date)
    print(f"데이터 형태: {df_bond.shape}")
    print(f"컬럼: {list(df_bond.columns)}")
    print(df_bond.head(3))
except Exception as e:
    print(f"오류: {e}")

# 8. 국내 주요 주가지수
print("\n[8] 주요 주가지수")
print("-" * 80)
indices = {
    'KS11': 'KOSPI',
    'KQ11': 'KOSDAQ',
    'KS50': 'KOSPI50',
    'KS100': 'KOSPI100'
}
for code, name in indices.items():
    try:
        df = fdr.DataReader(code, start_date, end_date)
        print(f"{name} ({code}): {df.shape[0]} 행")
    except Exception as e:
        print(f"{name} ({code}): 오류 - {e}")

print("\n" + "=" * 80)
print("FinanceDataReader 사용 가능 주요 데이터:")
print("  - 주식 OHLCV (시가, 고가, 저가, 종가, 거래량)")
print("  - 투자자별 순매수 데이터")
print("  - 주가지수 (KOSPI, KOSDAQ 등)")
print("  - 환율")
print("  - 국채 수익률")
print("  - 상장사 목록")
print("=" * 80)
