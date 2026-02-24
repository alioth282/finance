import streamlit as st
import pandas as pd
from pykrx import stock
import plotly.graph_objects as go
from datetime import date


st.set_page_config(page_title="KOR Stock PER/PBR & MA Viewer", layout="wide")


@st.cache_data
def fetch_data(ticker: str, start: str, end: str):
    """국내 주식 종가, PER, PBR 데이터 가져오기"""
    # 종가 데이터 (OHLCV)
    df_price = stock.get_market_ohlcv_by_date(start, end, ticker)
    df_price.index = pd.to_datetime(df_price.index)
    df_price = df_price.rename(columns={
        "시가": "Open",
        "고가": "High",
        "저가": "Low",
        "종가": "Close",
        "거래량": "Volume",
    })

    # 펀더멘탈 데이터 (PER, PBR)
    df_fund = stock.get_market_fundamental_by_date(start, end, ticker)
    df_fund.index = pd.to_datetime(df_fund.index)

    # 데이터 병합
    df = df_price.join(df_fund, how="left")
    return df


def make_band_chart(x, series, ma, upper, lower, name):
    """네이버 증시 스타일 밴드 차트 생성"""
    fig = go.Figure()
    
    # 1. 상단 밴드 (투명 선)
    fig.add_trace(go.Scatter(
        x=x, y=upper,
        mode="lines",
        name="Upper Band",
        line=dict(width=0, color="rgba(0,0,0,0)"),
        showlegend=False
    ))
    
    # 2. 하단 밴드 (음영 채우기로 밴드 영역 표시)
    fig.add_trace(go.Scatter(
        x=x, y=lower,
        mode="lines",
        name="Lower Band",
        line=dict(width=0, color="rgba(0,0,0,0)"),
        fillcolor='rgba(173, 216, 230, 0.3)',  # 라이트 블루 음영
        fill='tonexty',
        showlegend=False
    ))
    
    # 3. 이동평균 (중앙값 - 약한 점선)
    fig.add_trace(go.Scatter(
        x=x, y=ma,
        mode="lines",
        name=f"{name} MA",
        line=dict(color='darkgray', width=1.5, dash='dash'),
        hovertemplate='MA: %{y:.2f}<extra></extra>'
    ))
    
    # 4. 실제값 (굵은 선 - 강조)
    fig.add_trace(go.Scatter(
        x=x, y=series,
        mode="lines",
        name=name,
        line=dict(color='#1f77b4', width=2.5),
        hovertemplate='%{y:.2f}<extra></extra>'
    ))
    
    fig.update_layout(
        margin=dict(l=40, r=20, t=30, b=30),
        hovermode='x unified',
        plot_bgcolor='rgba(245, 245, 245, 0.5)',
        paper_bgcolor='white'
    )
    return fig


# 페이지 제목
st.title("📈 국내 주식 분석 — 종가, PER, PBR 밴드 및 이동평균")

# 사이드바 설정
with st.sidebar:
    st.header("⚙️ 설정")
    ticker = st.text_input("종목 코드 (예: 005930)", value="005930", help="한국거래소 상장 종목 코드")
    
    today = date.today()
    default_start = date(today.year - 1, today.month, today.day)
    
    col1, col2 = st.columns(2)
    with col1:
        start_dt = st.date_input("시작일", value=default_start)
    with col2:
        end_dt = st.date_input("종료일", value=today)
    
    st.divider()
    
    band_window = st.slider("밴드/이동평균 기간 (일)", 5, 120, 20, help="이동평균 및 표준편차 계산 기간")
    band_k = st.slider("밴드 폭 (표준편차 배수)", 0.5, 3.0, 1.5, 0.1, help="밴드 상·하단 거리")
    
    st.divider()
    
    ma_options = [5, 10, 20, 60, 120]
    ma_windows = st.multiselect("이동평균 기간 (복수 선택)", options=ma_options, default=[5, 20, 60])
    
    st.divider()
    
    show_table = st.checkbox("원본 데이터 테이블 표시", value=False)

# 입력 검증
if not ticker:
    st.warning("🔍 종목 코드를 입력하세요.")
    st.stop()

# 데이터 포맷팅
start_str = start_dt.strftime("%Y%m%d")
end_str = end_dt.strftime("%Y%m%d")

# 데이터 다운로드
with st.spinner("📊 데이터 다운로드 중..."):
    try:
        df = fetch_data(ticker, start_str, end_str)
    except Exception as e:
        st.error(f"❌ 데이터 조회 실패: {str(e)}")
        st.info("종목 코드와 날짜 범위를 확인하세요.")
        st.stop()

if df.empty:
    st.error("❌ 조회된 데이터가 없습니다. 종목 코드와 날짜를 확인하세요.")
    st.stop()

# 데이터 개요
st.subheader(f"📋 {ticker} 데이터 개요")
col1, col2, col3, col4 = st.columns(4)

last_close = df['Close'].iloc[-1]
first_close = df['Close'].iloc[0]
change = last_close - first_close
change_rate = (change / first_close) * 100

with col1:
    st.metric("최근 종가", f"₩{last_close:,.0f}")
with col2:
    st.metric("시작 종가", f"₩{first_close:,.0f}")
with col3:
    st.metric("변화액", f"₩{change:,.0f}", delta=change_rate)
with col4:
    st.metric("데이터 기간", f"{len(df)}일")

# 종가 차트
st.subheader("💹 종가 추이")
st.line_chart(df[['Close']])

# 원본 데이터 표시
if show_table:
    st.subheader("📑 원본 데이터")
    st.dataframe(df.tail(50), use_container_width=True)

# PER 밴드 차트
st.subheader("📊 PER 밴드")
if 'PER' in df.columns:
    per = df['PER'].dropna()
    if len(per) > band_window:
        per_ma = per.rolling(window=band_window).mean()
        per_std = per.rolling(window=band_window).std()
        per_upper = per_ma + band_k * per_std
        per_lower = per_ma - band_k * per_std

        fig_per = make_band_chart(df.index, per, per_ma, per_upper, per_lower, 'PER')
        fig_per.update_layout(title='', yaxis_title='PER (배)')
        st.plotly_chart(fig_per, use_container_width=True)
    else:
        st.warning("⚠️ PER 데이터가 충분하지 않습니다.")
else:
    st.info("ℹ️ 선택한 기간에 PER 데이터가 없습니다.")

# PBR 밴드 차트
st.subheader("📊 PBR 밴드")
if 'PBR' in df.columns:
    pbr = df['PBR'].dropna()
    if len(pbr) > band_window:
        pbr_ma = pbr.rolling(window=band_window).mean()
        pbr_std = pbr.rolling(window=band_window).std()
        pbr_upper = pbr_ma + band_k * pbr_std
        pbr_lower = pbr_ma - band_k * pbr_std

        fig_pbr = make_band_chart(df.index, pbr, pbr_ma, pbr_upper, pbr_lower, 'PBR')
        fig_pbr.update_layout(title='', yaxis_title='PBR (배)')
        st.plotly_chart(fig_pbr, use_container_width=True)
    else:
        st.warning("⚠️ PBR 데이터가 충분하지 않습니다.")
else:
    st.info("ℹ️ 선택한 기간에 PBR 데이터가 없습니다.")

# 이동평균 차트
st.subheader("📈 종가 이동평균 (MA)")
if ma_windows:
    fig_price = go.Figure()
    fig_price.add_trace(go.Scatter(x=df.index, y=df['Close'], mode='lines', 
                                    name='Close', line=dict(width=2, color='black')))
    
    colors = ['blue', 'red', 'green', 'orange', 'purple']
    for i, w in enumerate(sorted(set(ma_windows))):
        ma = df['Close'].rolling(window=w).mean()
        fig_price.add_trace(go.Scatter(x=df.index, y=ma, mode='lines', 
                                        name=f'MA {w}', line=dict(color=colors[i % len(colors)])))

    fig_price.update_layout(
        title='',
        yaxis_title='가격 (₩)',
        hovermode='x unified'
    )
    st.plotly_chart(fig_price, use_container_width=True)
else:
    st.info("ℹ️ 이동평균 기간을 선택하세요.")

# 푸터
st.divider()
st.markdown("""
### 📌 사용 예시
- **종목 코드**: 005930 (삼성전자), 000660 (SK하이닉스), 035720 (카카오)
- **밴드**: PER/PBR이 상단 밴드를 넘으면 고평가, 하단 밴드 아래면 저평가 신호
- **이동평균**: 단기·중기·장기 추세 파악에 활용

---
*데이터는 한국거래소(KRX)에서 실시간으로 조회됩니다*
""")
