"""
d:\Software_Teacher\Project\Sample\stoc_value_yfinance.py
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import yfinance as yf
from datetime import datetime, timedelta

# 페이지 설정
st.set_page_config(page_title="해외/국내 주식 분석 (yfinance)", layout="wide")

# 메인 제목 스타일링
st.markdown("""
<style>
    .main-title {
        font-size: 26px;
        font-weight: 600;
        color: #1f77b4;
        margin-bottom: 5px;
    }
    .sub-title {
        font-size: 13px;
        color: #666666;
        margin-bottom: 20px;
    }
</style>
""", unsafe_allow_html=True)

st.markdown("<div class='main-title'>📈 주식 분석 대시보드 (yfinance)</div>", unsafe_allow_html=True)
st.markdown("<div class='sub-title'>yfinance를 활용한 실시간 주가 및 정보 분석</div>", unsafe_allow_html=True)

# 인기 종목 코드 매핑 (국내 주식은 .KS 또는 .KQ 접미사 필요)
POPULAR_STOCKS = {
    "삼성전자": "005930.KS",
    "SK하이닉스": "000660.KS",
    "현대차": "005380.KS",
    "NAVER": "035420.KS",
    "카카오": "035720.KS",
    "LG에너지솔루션": "373220.KS",
    "Apple": "AAPL",
    "Tesla": "TSLA",
    "Microsoft": "MSFT",
    "NVIDIA": "NVDA"
}

# 사이드바 설정
st.sidebar.header("설정")

# 종목 선택 (텍스트 입력 또는 선택)
stock_name = st.sidebar.selectbox("인기 종목 선택", ["직접 입력"] + list(POPULAR_STOCKS.keys()))

if stock_name == "직접 입력":
    ticker_input = st.sidebar.text_input("종목 코드 입력", value="005930.KS", placeholder="예: 005930.KS 또는 AAPL")
    ticker = ticker_input.upper()
else:
    ticker = POPULAR_STOCKS[stock_name]

# 날짜 설정
today = datetime.now().date()
two_years_ago = (datetime.now() - timedelta(days=365*2)).date()

end_date_input = st.sidebar.date_input("종료 날짜", value=today, max_value=today)
start_date_input = st.sidebar.date_input("시작 날짜", value=two_years_ago, max_value=end_date_input)

# 데이터 로드 버튼
if st.sidebar.button("데이터 불러오기"):
    if not ticker:
        st.error("종목 코드를 입력해주세요.")
    else:
        try:
            # 1. 데이터 가져오기 (yfinance)
            with st.spinner('데이터를 가져오는 중입니다...'):
                # Ticker 객체 생성
                stock = yf.Ticker(ticker)
                
                # OHLCV 데이터 조회
                df_price = stock.history(start=start_date_input, end=end_date_input)
                
                if df_price.empty:
                    st.error(f"데이터를 찾을 수 없습니다. 종목 코드({ticker})를 확인해주세요.")
                    st.stop()

                # 컬럼 이름 한글로 변경 (편의상)
                df_price = df_price.rename(columns={
                    'Open': '시가', 'High': '고가', 'Low': '저가', 
                    'Close': '종가', 'Volume': '거래량'
                })
                
                # 등락률 계산
                df_price['등락률'] = df_price['종가'].pct_change() * 100

                # 펀더멘탈 정보 (현재 기준)
                info = stock.info

            # 2. 종목 정보 표시
            st.markdown(f"### {info.get('shortName', ticker)} ({ticker})")
            st.markdown("---")

            # 2-1. 최근 주가 정보
            st.markdown("#### 📌 최근 주가 정보")
            last_data = df_price.iloc[-1]
            
            closing_price = last_data['종가']
            change_rate = last_data['등락률']
            change_color = "🔴" if change_rate > 0 else "🔵" if change_rate < 0 else "⚪"
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("시가", f"{int(last_data['시가']):,}")
            with col2:
                st.metric("고가", f"{int(last_data['고가']):,}")
            with col3:
                st.metric("저가", f"{int(last_data['저가']):,}")
            with col4:
                st.metric("종가", f"{int(closing_price):,}", f"{change_color} {change_rate:+.2f}%")
            
            col1, col2 = st.columns(2)
            with col1:
                st.metric("거래량", f"{int(last_data['거래량']):,} 주")
            with col2:
                # 거래대금은 근사치 (종가 * 거래량)
                trading_value = int(last_data['거래량'] * closing_price)
                st.metric("거래대금(추정)", f"{trading_value:,}")

            st.divider()

            # 2-2. 펀더멘탈 정보 (현재 기준)
            st.markdown("#### 📊 펀더멘탈 정보 (현재 기준)")
            
            # yfinance info 키 매핑
            # trailingPE: PER, priceToBook: PBR, trailingEps: EPS, dividendYield: 배당수익률
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                eps = info.get('trailingEps')
                st.metric("EPS", f"{eps:,.0f}" if eps else "N/A")
            with col2:
                per = info.get('trailingPE')
                st.metric("PER", f"{per:.2f}배" if per else "N/A")
            with col3:
                bps = info.get('bookValue')
                st.metric("BPS", f"{bps:,.0f}" if bps else "N/A")
            with col4:
                pbr = info.get('priceToBook')
                st.metric("PBR", f"{pbr:.2f}배" if pbr else "N/A")
            
            col1, col2 = st.columns(2)
            with col1:
                div_yield = info.get('dividendYield')
                div_str = f"{div_yield*100:.2f}%" if div_yield else "N/A"
                st.metric("배당수익률", div_str)
            with col2:
                dps = info.get('dividendRate')
                st.metric("주당배당금", f"{dps:,.0f}" if dps else "N/A")

            st.divider()

            # 3. 차트 생성
            st.markdown("#### 📊 분석 차트")
            
            # 이동평균선 차트
            fig_ma = go.Figure()
            
            fig_ma.add_trace(
                go.Scatter(x=df_price.index, y=df_price['종가'], name='종가', line=dict(color='black', width=2), mode='lines')
            )
            fig_ma.add_trace(
                go.Scatter(x=df_price.index, y=df_price['종가'].rolling(window=5).mean(), name='5일 MA', mode='lines')
            )
            fig_ma.add_trace(
                go.Scatter(x=df_price.index, y=df_price['종가'].rolling(window=20).mean(), name='20일 MA', mode='lines')
            )
            fig_ma.add_trace(
                go.Scatter(x=df_price.index, y=df_price['종가'].rolling(window=60).mean(), name='60일 MA', mode='lines')
            )
            
            fig_ma.update_layout(
                height=500,
                hovermode='x unified',
                title_text="주가 및 이동평균선",
                font=dict(family="Malgun Gothic", size=12),
                showlegend=True,
                margin=dict(l=20, r=20, t=50, b=20)
            )
            fig_ma.update_yaxes(title_text="가격", tickformat=",", showgrid=True)
            fig_ma.update_xaxes(title_text="날짜", showgrid=True)
            
            st.plotly_chart(fig_ma, use_container_width=True)
            
            st.info("※ yfinance는 과거 일별 PER/PBR 데이터를 제공하지 않아 밴드 차트는 제외되었습니다.")

            # 데이터 표 표시
            with st.expander("원본 데이터 보기"):
                st.dataframe(df_price.sort_index(ascending=False), use_container_width=True)

        except Exception as e:
            st.error(f"데이터를 가져오는데 실패했습니다. 에러: {e}")
else:
    st.info("왼쪽 사이드바에서 종목을 선택하고 '데이터 불러오기' 버튼을 눌러주세요.")
