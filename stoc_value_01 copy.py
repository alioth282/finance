import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from pykrx import stock
from datetime import datetime, timedelta

st.set_page_config(page_title="국내주식 분석 대시보드", layout="wide")

st.title("📈 국내 주식 PER/PBR 밴드 분석")

# 사이드바 설정
st.sidebar.header("설정")
ticker = st.sidebar.text_input("종목 코드 입력", value="005930") # 기본값 삼성전자
years = st.sidebar.slider("조회 기간 (년)", 1, 5, 2)

# 데이터 로드 버튼
if st.sidebar.button("데이터 불러오기"):
    try:
        # 1. 날짜 설정
        end_date = datetime.now().strftime("%Y%m%d")
        start_date = (datetime.now() - timedelta(days=365*years)).strftime("%Y%m%d")

        # 종목명 가져오기
        name = stock.get_market_ticker_name(ticker)
        st.subheader(f"{name} ({ticker}) 분석 결과")

        # 2. 데이터 가져오기
        with st.spinner('데이터를 가져오는 중입니다...'):
            df_price = stock.get_market_ohlcv(start_date, end_date, ticker)
            df_fund = stock.get_market_fundamental(start_date, end_date, ticker)
            
            # 데이터 합치기
            df = pd.concat([df_price['종가'], df_fund[['EPS', 'BPS']]], axis=1).dropna()

        # 2-1. 마지막 날짜의 OHLCV 정보 표시
        st.markdown("### 📈 주식 정보")
        
        # OHLCV 마지막 정보
        st.markdown("#### 📌 최근 주가 정보")
        last_price_data = df_price.iloc[-1]
        last_date = df_price.index[-1]
        
        # 등락률 계산
        closing_price = last_price_data['종가']
        opening_price = last_price_data['시가']
        change_rate = last_price_data['등락률']
        
        # 컬러 설정 (상승: 빨강, 하락: 파랑, 보합: 검정)
        change_color = "🔴" if change_rate > 0 else "🔵" if change_rate < 0 else "⚪"
        
        # 마지막 데이터 표시
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("시가", f"₩{int(opening_price):,}")
        with col2:
            st.metric("고가", f"₩{int(last_price_data['고가']):,}")
        with col3:
            st.metric("저가", f"₩{int(last_price_data['저가']):,}")
        with col4:
            st.metric("종가", f"₩{int(closing_price):,}", f"{change_color} {change_rate:+.2f}%")
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("거래량", f"{int(last_price_data['거래량']):,} 주")
        with col2:
            trading_value = int(last_price_data['거래량']) * int(closing_price)
            st.metric("거래대금", f"₩{trading_value:,}")

        # OHLCV 데이터 정보 expander
        with st.expander("📊 OHLCV 데이터 타입 및 결측치"):
            info_df_price = pd.DataFrame({
                '컬럼': df_price.columns,
                '데이터타입': [str(df_price[col].dtype) for col in df_price.columns],
                '결측치 개수': [df_price[col].isna().sum() for col in df_price.columns],
                '결측치 비율(%)': [round(df_price[col].isna().sum() / len(df_price) * 100, 2) for col in df_price.columns]
            })
            st.dataframe(info_df_price, use_container_width=True)

        st.divider()

        # 펀더멘탈 데이터 정보
        st.markdown("#### 📊 펀더멘탈 정보")
        
        last_fund_data = df_fund.iloc[-1]
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("EPS", f"₩{int(last_fund_data['EPS']):,}")
        with col2:
            per_value = last_fund_data['PER'] if 'PER' in last_fund_data and pd.notna(last_fund_data['PER']) else 0
            st.metric("PER", f"{float(per_value):.2f}배" if per_value > 0 else "N/A")
        with col3:
            st.metric("BPS", f"₩{int(last_fund_data['BPS']):,}")
        with col4:
            pbr_value = last_fund_data['PBR'] if 'PBR' in last_fund_data and pd.notna(last_fund_data['PBR']) else 0
            st.metric("PBR", f"{float(pbr_value):.2f}배" if pbr_value > 0 else "N/A")
        
        col1, col2 = st.columns(2)
        with col1:
            div_value = last_fund_data['DIV'] if 'DIV' in last_fund_data and pd.notna(last_fund_data['DIV']) else 0
            st.metric("배당수익률(DIV)", f"{float(div_value):.2f}%" if div_value > 0 else "N/A")
        with col2:
            dps_value = last_fund_data['DPS'] if 'DPS' in last_fund_data and pd.notna(last_fund_data['DPS']) else 0
            st.metric("주당배당금(DPS)", f"₩{int(dps_value):,}")

        # 펀더멘탈 데이터 정보 expander
        with st.expander("📊 펀더멘탈 데이터 타입 및 결측치"):
            info_df_fund = pd.DataFrame({
                '컬럼': df_fund.columns,
                '데이터타입': [str(df_fund[col].dtype) for col in df_fund.columns],
                '결측치 개수': [df_fund[col].isna().sum() for col in df_fund.columns],
                '결측치 비율(%)': [round(df_fund[col].isna().sum() / len(df_fund) * 100, 2) for col in df_fund.columns]
            })
            st.dataframe(info_df_fund, use_container_width=True)

        st.divider()

        # 3. 차트 생성 (plotly를 사용한 interactive 차트)
        fig = make_subplots(
            rows=3, cols=1,
            subplot_titles=("이동평균선 차트", "PER 밴드 차트", "PBR 밴드 차트"),
            vertical_spacing=0.12,
            specs=[[{}], [{}], [{}]]
        )

        # (1) 이동평균선 차트
        fig.add_trace(
            go.Scatter(x=df.index, y=df['종가'], name='종가', line=dict(color='black', width=2), mode='lines', legendgroup='group1'),
            row=1, col=1
        )
        fig.add_trace(
            go.Scatter(x=df.index, y=df['종가'].rolling(window=5).mean(), name='5일 이평선', mode='lines', legendgroup='group1'),
            row=1, col=1
        )
        fig.add_trace(
            go.Scatter(x=df.index, y=df['종가'].rolling(window=20).mean(), name='20일 이평선', mode='lines', legendgroup='group1'),
            row=1, col=1
        )
        fig.add_trace(
            go.Scatter(x=df.index, y=df['종가'].rolling(window=60).mean(), name='60일 이평선', mode='lines', legendgroup='group1'),
            row=1, col=1
        )

        # (2) PER 밴드 차트
        fig.add_trace(
            go.Scatter(x=df.index, y=df['종가'], name='종가', line=dict(color='black', width=2), mode='lines', legendgroup='group2'),
            row=2, col=1
        )
        per_levels = [10, 15, 20, 25]
        for level in per_levels:
            fig.add_trace(
                go.Scatter(x=df.index, y=df['EPS'] * level, name=f'PER {level}x', mode='lines', line=dict(dash='dash'), legendgroup='group2'),
                row=2, col=1
            )

        # (3) PBR 밴드 차트
        fig.add_trace(
            go.Scatter(x=df.index, y=df['종가'], name='종가', line=dict(color='black', width=2), mode='lines', legendgroup='group3'),
            row=3, col=1
        )
        pbr_levels = [1.0, 1.2, 1.4, 1.6]
        for level in pbr_levels:
            fig.add_trace(
                go.Scatter(x=df.index, y=df['BPS'] * level, name=f'PBR {level}x', mode='lines', line=dict(dash='dash'), legendgroup='group3'),
                row=3, col=1
            )

        # 레이아웃 설정
        fig.update_layout(
            height=900,
            hovermode='x unified',
            title_text="종목 분석 차트",
            font=dict(family="Malgun Gothic", size=11),
            showlegend=True,
            margin=dict(l=80, r=50, t=100, b=80)
        )

        # y축, x축 설정 (축 표시)
        for row in range(1, 4):
            fig.update_yaxes(title_text="가격 (원)", row=row, col=1, showgrid=True, zeroline=False)
            fig.update_xaxes(title_text="날짜", row=row, col=1, showgrid=True, zeroline=False)
        
        # Streamlit에 차트 표시
        st.plotly_chart(fig, use_container_width=True)

        # 데이터 표 표시
        with st.expander("원본 데이터 보기"):
            st.write(df.tail(100))

    except Exception as e:
        st.error(f"데이터를 가져오는데 실패했습니다. 종목 코드를 확인해주세요. 에러: {e}")
else:
    st.info("왼쪽 사이드바에서 종목 코드를 입력하고 버튼을 눌러주세요.")