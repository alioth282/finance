"""
pykrx를 사용한 종목 탐색적 자료분석(EDA)
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
from pykrx import stock
import warnings
warnings.filterwarnings('ignore')

# 한글 폰트 설정
plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['axes.unicode_minus'] = False

def get_stock_list():
    """메시지 출력 (pykrx에서 종목 목록 조회는 별도 방법 필요)"""
    print("=== 종목 선택 ===")
    print("분석할 종목 코드를 입력하세요.")
    print("예시: 005930(삼성전자), 000660(SK하이닉스), 035720(카카오)")
    return None

def validate_ticker(ticker):
    """종목 코드 유효성 검사 (OHLCV 데이터 조회로 확인)
    
    Args:
        ticker (str): 종목 코드 (예: '005930' - 삼성전자)
    
    Returns:
        bool: 유효한 종목 코드 여부
    """
    try:
        today = datetime.today().strftime('%Y%m%d')
        # 최근 60일 범위에서 데이터 조회 (주말/휴장일 고려)
        start_date = (datetime.today() - timedelta(days=60)).strftime('%Y%m%d')
        test_data = stock.get_market_ohlcv(start_date, today, ticker)
        return len(test_data) > 0
    except Exception as e:
        print(f"  [디버그] 조회 오류: {e}")
        return False

def get_ohlcv_data(ticker, start_date, end_date):
    """OHLCV 데이터 조회
    
    Args:
        ticker (str): 종목 코드
        start_date (str): 시작 날짜 (YYYYMMDD)
        end_date (str): 종료 날짜 (YYYYMMDD)
    
    Returns:
        DataFrame: OHLCV 데이터
    """
    try:
        print(f"\n>>> OHLCV 데이터 조회 ({start_date} ~ {end_date})")
        ohlcv = stock.get_market_ohlcv(start_date, end_date, ticker)
        print(f"조회된 거래일: {len(ohlcv)}일")
        return ohlcv
    except Exception as e:
        print(f"OHLCV 데이터 조회 오류: {e}")
        return None

def get_fundamental_data(ticker, start_date=None, end_date=None):
    """펀더멘탈 데이터 조회
    
    Args:
        ticker (str): 종목 코드
        start_date (str, optional): 시작 날짜 (YYYYMMDD)
        end_date (str, optional): 종료 날짜 (YYYYMMDD)
    
    Returns:
        DataFrame: 펀더멘탈 데이터
    """
    try:
        print(f"\n>>> 펀더멘탈 데이터 조회")
        today = datetime.today().strftime('%Y%m%d')
        if start_date is None and end_date is None:
            end_date = today
            start_date = (datetime.today() - timedelta(days=365)).strftime('%Y%m%d')
        
        fundamental = stock.get_market_fundamental(start_date, end_date, ticker)
        print(f"조회된 데이터 행 수: {len(fundamental)}")
        return fundamental
    except Exception as e:
        print(f"펀더멘탈 데이터 조회 오류: {e}")
        return None

def explore_ohlcv(df, ticker):
    """OHLCV 데이터 탐색
    
    Args:
        df (DataFrame): OHLCV 데이터
        ticker (str): 종목 코드
    """
    print("\n" + "="*50)
    print("OHLCV 데이터 탐색적 분석")
    print("="*50)
    
    if df is None or df.empty:
        print("데이터가 없습니다.")
        return
    
    # 기본 정보
    print(f"\n[1] 기본 통계 정보")
    print(f"기간: {df.index[0]} ~ {df.index[-1]}")
    print(f"거래일 수: {len(df)}")
    print(f"\n>>> 수치형 칼럼 통계:")
    print(df.describe())
    
    # 데이터 타입 및 결측치 확인
    print(f"\n[2] 데이터 품질 확인")
    print(f"데이터 타입:\n{df.dtypes}")
    print(f"\n결측치:\n{df.isnull().sum()}")
    
    # 가격 정보
    print(f"\n[3] 가격 정보 (원)")
    print(f"최고가: {df['고가'].max():,.0f}원 ({df['고가'].idxmax()})")
    print(f"최저가: {df['저가'].min():,.0f}원 ({df['저가'].idxmin()})")
    print(f"평균가: {df['종가'].mean():,.0f}원")
    
    # 거래량 정보
    print(f"\n[4] 거래량 정보")
    avg_volume = df['거래량'].mean()
    max_volume = df['거래량'].max()
    print(f"평균 거래량: {avg_volume:,.0f}주")
    print(f"최대 거래량: {max_volume:,.0f}주 ({df['거래량'].idxmax()})")
    
    # 변동성 분석
    print(f"\n[5] 변동성 분석")
    df['일일_수익률'] = df['종가'].pct_change() * 100
    df['변동율'] = ((df['고가'] - df['저가']) / df['저가'] * 100)
    
    print(f"평균 일일 수익률: {df['일일_수익률'].mean():.2f}%")
    print(f"일일 수익률 표준편차: {df['일일_수익률'].std():.2f}%")
    print(f"최대 수익률(1일): {df['일일_수익률'].max():.2f}%")
    print(f"최대 손실률(1일): {df['일일_수익률'].min():.2f}%")
    print(f"평균 일일 변동율: {df['변동율'].mean():.2f}%")

def explore_fundamental(df, ticker):
    """펀더멘탈 데이터 탐색
    
    Args:
        df (DataFrame): 펀더멘탈 데이터
        ticker (str): 종목 코드
    """
    print("\n" + "="*50)
    print("펀더멘탈 데이터 탐색적 분석")
    print("="*50)
    
    if df is None or df.empty:
        print("펀더멘탈 데이터가 없습니다.")
        return
    
    print(f"\n[1] 기본 정보")
    print(f"기간: {df.index[0]} ~ {df.index[-1]}")
    print(f"데이터 행 수: {len(df)}")
    
    print(f"\n[2] 칼럼 정보")
    print(f"칼럼명: {df.columns.tolist()}")
    print(f"데이터 타입:\n{df.dtypes}")
    
    print(f"\n[3] 결측치 정보")
    print(df.isnull().sum())
    
    print(f"\n[4] 통계 정보")
    print(df.describe())
    
    # 최신 데이터 출력
    print(f"\n[5] 최신 펀더멘탈 데이터")
    print(df.tail())

def visualize_data(ohlcv_df, ticker):
    """OHLCV 데이터 시각화
    
    Args:
        ohlcv_df (DataFrame): OHLCV 데이터
        ticker (str): 종목 코드
    """
    if ohlcv_df is None or ohlcv_df.empty:
        print("시각화할 데이터가 없습니다.")
        return
    
    # 추가 지표 계산
    ohlcv_df['일일_수익률'] = ohlcv_df['종가'].pct_change() * 100
    ohlcv_df['MA20'] = ohlcv_df['종가'].rolling(window=20).mean()
    ohlcv_df['MA60'] = ohlcv_df['종가'].rolling(window=60).mean()
    
    fig = plt.figure(figsize=(14, 10))
    
    # 1. 종가 및 이동평균선
    ax1 = plt.subplot(3, 1, 1)
    ax1.plot(ohlcv_df.index, ohlcv_df['종가'], label='Close Price', linewidth=1.5, color='blue')
    ax1.plot(ohlcv_df.index, ohlcv_df['MA20'], label='20-day MA', alpha=0.7, color='orange')
    ax1.plot(ohlcv_df.index, ohlcv_df['MA60'], label='60-day MA', alpha=0.7, color='red')
    ax1.set_title(f'{ticker} - Stock Price & Moving Averages', fontsize=12, fontweight='bold')
    ax1.set_ylabel('Price (KRW)')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # 2. 거래량
    ax2 = plt.subplot(3, 1, 2)
    colors = ['green' if ohlcv_df['종가'].iloc[i] >= ohlcv_df['시가'].iloc[i] else 'red' 
              for i in range(len(ohlcv_df))]
    ax2.bar(ohlcv_df.index, ohlcv_df['거래량'], color=colors, alpha=0.6)
    ax2.set_title(f'{ticker} - Trading Volume', fontsize=12, fontweight='bold')
    ax2.set_ylabel('Volume')
    ax2.grid(True, alpha=0.3)
    
    # 3. 일일 수익률 히스토그램
    ax3 = plt.subplot(3, 1, 3)
    ax3.hist(ohlcv_df['일일_수익률'].dropna(), bins=50, color='skyblue', edgecolor='black', alpha=0.7)
    ax3.axvline(ohlcv_df['일일_수익률'].mean(), color='red', linestyle='--', 
                linewidth=2, label=f'Mean: {ohlcv_df["일일_수익률"].mean():.2f}%')
    ax3.set_title(f'{ticker} - Daily Return Distribution', fontsize=12, fontweight='bold')
    ax3.set_xlabel('Daily Return (%)')
    ax3.set_ylabel('Frequency')
    ax3.legend()
    ax3.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(f'stock_eda_{ticker}.png', dpi=100, bbox_inches='tight')
    print(f"\n그래프 저장: stock_eda_{ticker}.png")
    plt.show()

def main():
    """메인 함수"""
    print("="*50)
    print("pykrx를 이용한 주식 탐색적 자료분석(EDA)")
    print("="*50)
    
    # 1. 종목 선택
    print("\n[Step 1] 종목 선택")
    
    # 종목 목록 보기
    get_stock_list()
    
    # 사용자로부터 종목 코드 입력
    while True:
        ticker = input("\n분석할 종목 코드를 입력하세요 (6자리): ").strip()
        
        if not ticker or len(ticker) != 6 or not ticker.isdigit():
            print("❌ 6자리 숫자 형식의 종목 코드를 입력하세요.")
            continue
        
        if not validate_ticker(ticker):
            print(f"❌ '{ticker}'는 존재하지 않는 종목이거나 데이터를 조회할 수 없습니다.")
            print("다시 입력해주세요.")
            continue
        
        print(f"✓ 선택된 종목: {ticker}")
        break
    
    # 2. 분석 기간 설정
    print("\n[Step 2] 분석 기간 설정")
    end_date = datetime.today().strftime('%Y%m%d')
    start_date = (datetime.today() - timedelta(days=365)).strftime('%Y%m%d')
    print(f"분석 기간: {start_date} ~ {end_date} (최근 1년)")
    
    # 3. 데이터 조회
    print("\n[Step 3] 데이터 조회")
    ohlcv_df = get_ohlcv_data(ticker, start_date, end_date)
    fundamental_df = get_fundamental_data(ticker, start_date, end_date)
    
    # 4. 데이터 탐색 분석
    print("\n[Step 4] 탐색적 자료분석")
    
    if ohlcv_df is not None:
        explore_ohlcv(ohlcv_df, ticker)
    
    if fundamental_df is not None:
        explore_fundamental(fundamental_df, ticker)
    
    # 5. 시각화
    print("\n[Step 5] 시각화")
    if ohlcv_df is not None:
        visualize_data(ohlcv_df, ticker)
    
    # 6. 데이터 저장
    print("\n[Step 6] 데이터 저장")
    if ohlcv_df is not None:
        ohlcv_df.to_csv(f'ohlcv_{ticker}.csv')
        print(f"OHLCV 데이터 저장: ohlcv_{ticker}.csv")
    
    if fundamental_df is not None:
        fundamental_df.to_csv(f'fundamental_{ticker}.csv')
        print(f"펀더멘탈 데이터 저장: fundamental_{ticker}.csv")
    
    print("\n분석 완료!")

if __name__ == "__main__":
    main()
