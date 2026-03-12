import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from pykrx import stock
from datetime import datetime, timedelta

st.set_page_config(page_title="국내주식 분석 대시보드", layout="wide")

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
    h2 {
        font-size: 20px;
        font-weight: 600;
        color: #1f77b4;
        margin-top: 10px;
        margin-bottom: 15px;
    }
    h3 {
        font-size: 18px;
        font-weight: 600;
        color: #333333;
        margin-top: 8px;
        margin-bottom: 12px;
    }
    h4 {
        font-size: 16px;
        font-weight: 500;
        color: #444444;
        margin-top: 6px;
        margin-bottom: 10px;
    }
    h5 {
        font-size: 14px;
        font-weight: 500;
        color: #555555;
        margin-top: 4px;
        margin-bottom: 8px;
    }
</style>
""", unsafe_allow_html=True)

st.markdown("<div class='main-title'>📈 국내 주식 PER/PBR 밴드 분석</div>", unsafe_allow_html=True)
st.markdown("<div class='sub-title'>종목의 실시간 가격 정보 및 밴드 분석</div>", unsafe_allow_html=True)

# --- 데이터 로딩 함수 (캐싱 및 안정성 강화) ---

@st.cache_data(ttl=600) # 10분 캐시
def fetch_latest_price(ticker, date_str):
    """지정한 날짜의 최신 주가 정보를 API로 조회하고 캐싱합니다."""
    return stock.get_market_ohlcv(date_str, date_str, ticker)

# 종목명 조회 캐싱
@st.cache_data(ttl=3600)
def get_ticker_name(ticker):
    try:
        return stock.get_market_ticker_name(ticker)
    except Exception:
        return ticker

def load_csv_robustly(file_uploader):
    """업로드된 CSV 파일을 UTF-8 또는 CP949로 읽어옵니다."""
    if file_uploader is None:
        return None
    try:
        return pd.read_csv(file_uploader, index_col=0, parse_dates=True, encoding='utf-8')
    except UnicodeDecodeError:
        file_uploader.seek(0)
        return pd.read_csv(file_uploader, index_col=0, parse_dates=True, encoding='cp949')

# 사이드바 설정
st.sidebar.header("설정")

ticker = st.sidebar.text_input("종목코드", value="005930")

# 날짜 설정
today = datetime.now().date()
two_years_ago = (datetime.now() - timedelta(days=365*2)).date()

end_date_input = st.sidebar.date_input(
    "종료 날짜",
    value=today,
    max_value=today
)

start_date_input = st.sidebar.date_input(
    "시작 날짜",
    value=two_years_ago,
    max_value=end_date_input
)

# 펀더멘탈/시세 데이터 CSV 파일 설정
fund_csv_file = st.sidebar.file_uploader("데이터(펀더멘탈/시세) CSV 파일 업로드", type=['csv'])

# 데이터 로드 버튼
if st.sidebar.button("데이터 불러오기"):
    if not ticker:
        st.error("유효한 종목 코드를 입력해주세요.")
    else:
        try:
            # 1. 날짜 설정
            end_date = end_date_input.strftime("%Y%m%d")
            start_date = start_date_input.strftime("%Y%m%d")

            # 선택된 종목명과 코드로 제목 표시
            st.markdown(f"### {get_ticker_name(ticker)} ({ticker})")
            st.markdown("---")

            # 2. 데이터 가져오기
            df_price = None
            df_fund = None
            df = None
            has_fundamental_data = False
            available_cols = []

            with st.spinner('데이터를 가져오는 중입니다...'):
                # [변경] 최근 주가 정보는 API로 실시간 조회 (종료 날짜 기준 1일)
                df_latest = fetch_latest_price(ticker, end_date)

                # [개선] 펀더멘탈 데이터 CSV 파일 한 번만 읽기
                df_fund_5y = None
                if fund_csv_file is not None:
                    try:
                        df_fund_5y = load_csv_robustly(fund_csv_file)
                        df_fund_5y = df_fund_5y.sort_index()
                    except Exception as e:
                        st.error(f"CSV 파일 처리 중 오류 발생: {e}")
                        st.info("파일의 인코딩(utf-8, cp949) 또는 형식을 확인해주세요.")
                else:
                    st.error("분석을 위한 데이터 CSV 파일을 업로드해주세요.")
                    st.stop()
                
                # [변경] 펀더멘탈 데이터에서 시세 데이터(종가) 추출
                df_price_5y = df_fund_5y.copy()
                if '등락률' not in df_price_5y.columns and '종가' in df_price_5y.columns:
                    df_price_5y['등락률'] = df_price_5y['종가'].pct_change() * 100

                # [개선] 사용자 선택 기간에 맞춰 데이터 슬라이싱
                df_price = df_price_5y.loc[pd.to_datetime(start_date):pd.to_datetime(end_date)]
                df_fund = df_fund_5y.loc[pd.to_datetime(start_date):pd.to_datetime(end_date)]

                if df_fund is None:
                    st.info("펀더멘탈 분석을 하려면 CSV 파일을 업로드해주세요.")
                
                # 펀더멘탈 데이터 후처리
                if df_fund is not None and not df_fund.empty:
                    # EPS가 0인 경우 결측치(NaN)로 처리
                    if 'EPS' in df_fund.columns:
                        df_fund['EPS'] = df_fund['EPS'].replace(0, np.nan)

                    required_cols = ['EPS', 'BPS', 'PER', 'PBR', '배당수익률', '주당배당금']
                    available_cols = [col for col in required_cols if col in df_fund.columns]
                    
                    if available_cols:
                        has_fundamental_data = True
                        df = pd.concat([df_price['종가'], df_fund[available_cols]], axis=1).dropna()
                        # [안정성] 데이터 병합 후 비어있는지 확인
                        if df.empty:
                            st.warning("선택한 기간에 유효한 데이터가 없습니다 (결측치 제거 후). 펀더멘탈 정보가 표시되지 않을 수 있습니다.")
                            has_fundamental_data = False # 데이터가 없으므로 False로 전환
                    elif fund_csv_file is not None: # CSV 파일이 있는데 컬럼이 없는 경우에만 경고
                        st.warning(f"업로드된 CSV 파일에 펀더멘탈 컬럼이 부족합니다. ({required_cols})")
                        st.info(f"파일에 있는 컬럼: {list(df_fund.columns)}")

            if not has_fundamental_data:
                st.warning("펀더멘탈 데이터를 조회할 수 없거나 주요 지표가 없어, 주가 관련 정보만 표시됩니다.")
                df = df_price.copy()

            # 2-1. 마지막 날짜의 OHLCV 정보 표시
            st.markdown("#### 📈 주식 정보")
            
            # OHLCV 마지막 정보
            st.markdown("#### 📌 최근 주가 정보")
            
            # [변경] API로 가져온 최신 데이터 사용 (데이터가 없으면 CSV의 마지막 데이터 사용)
            if df_latest is not None and not df_latest.empty:
                last_price_data = df_latest.iloc[-1]
            else:
                st.warning("선택한 종료 날짜의 실시간 주가 정보를 가져올 수 없어(휴장일 등) CSV 데이터를 표시합니다.")
                last_price_data = df_price.iloc[-1]
            
            # 등락률 계산
            closing_price = last_price_data['종가']
            opening_price = last_price_data['시가']
            #change_rate = ((closing_price - opening_price) / opening_price * 100) if opening_price > 0 else 0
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
                if '거래대금' in last_price_data:
                    trading_value = int(last_price_data['거래대금'])
                else:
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

            if has_fundamental_data:
                st.divider()

                # 펀더멘탈 데이터 정보
                st.markdown("#### 📊 펀더멘탈 정보")
                
                # [안정성] df가 비어있지 않을 때만 마지막 데이터 접근
                if has_fundamental_data and not df.empty:
                    last_data = df.iloc[-1]
                else:
                    # df가 비어있으면, 빈 Series를 만들어 오류 방지
                    last_data = pd.Series(dtype='float64')
                
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    if 'EPS' in available_cols:
                        st.metric("EPS", f"₩{int(last_data['EPS']):,}")
                    else:
                        st.metric("EPS", "데이터 없음")
                with col2:
                    per_value = last_data['PER'] if 'PER' in last_data and pd.notna(last_data['PER']) else 0
                    st.metric("PER", f"{float(per_value):.2f}배" if per_value > 0 else "N/A")
                with col3:
                    if 'BPS' in available_cols:
                        st.metric("BPS", f"₩{int(last_data['BPS']):,}")
                    else:
                        st.metric("BPS", "데이터 없음")
                with col4:
                    pbr_value = last_data['PBR'] if 'PBR' in last_data and pd.notna(last_data['PBR']) else 0
                    st.metric("PBR", f"{float(pbr_value):.2f}배" if pbr_value > 0 else "N/A")
                
                col1, col2 = st.columns(2)
                with col1:
                    div_value = last_data['배당수익률'] if '배당수익률' in last_data and pd.notna(last_data['배당수익률']) else 0
                    st.metric("배당수익률(DIV)", f"{float(div_value):.2f}%" if div_value > 0 else "N/A")
                with col2:
                    dps_value = last_data['주당배당금'] if '주당배당금' in last_data and pd.notna(last_data['주당배당금']) else 0
                    st.metric("주당배당금(DPS)", f"₩{int(dps_value):,}")

                # 펀더멘탈 데이터 정보 expander
                with st.expander("📊 펀더멘탈 데이터 타입 및 결측치"):
                    if has_fundamental_data:
                        info_df_fund = pd.DataFrame({
                            '컬럼': available_cols,
                            '데이터타입': [str(df_fund[col].dtype) for col in available_cols],
                            '결측치 개수': [df_fund[col].isna().sum() for col in available_cols],
                            '결측치 비율(%)': [round(df_fund[col].isna().sum() / len(df_fund) * 100, 2) for col in available_cols]
                        })
                        st.dataframe(info_df_fund, use_container_width=True)
                    else:
                        st.info("표시할 펀더멘탈 데이터가 없습니다.")

            st.divider()

            # 3. 차트 생성
            st.markdown("#### 📊 분석 차트")
            
            # 3-1. 이동평균선 차트 (사용자 선택 기간)
            st.markdown("##### 이동평균선 차트")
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
                height=520,
                hovermode='x unified',
                title_text="이동평균선 분석",
                font=dict(family="Malgun Gothic", size=11),
                showlegend=True,
                margin=dict(l=80, r=50, t=80, b=80)
            )
            fig_ma.update_yaxes(title_text="가격 (원)", tickformat=",.0f", showgrid=True, zeroline=False)
            fig_ma.update_xaxes(title_text="날짜", tickformat='%Y/%m/%d', showgrid=True, zeroline=False)
            
            st.plotly_chart(fig_ma, use_container_width=True)
            
            # 이동평균선 해석
            st.markdown("""
            - **하락 추세 신호**: 5일 MA선이 20일 MA선을 아래로 돌파하였다면 주가가 하락 추세이므로 **매도 후보로 참고할 수 있습니다**.
            - **상승 추세 신호**: 종가가 20일 MA 위에 있고 5일 MA선이 20일 MA선을 위로 돌파하였다면 주가가 강한 상승 추세이므로 **매수 후보로 참고할 수 있습니다**.
            """)
            
            if has_fundamental_data:
                df_5y = pd.DataFrame() # df_5y가 정의되지 않는 경우를 방지하기 위해 초기화
                try:
                    if df_fund_5y is None or df_fund_5y.empty:
                        st.warning("5년치 펀더멘탈 데이터가 없어 밴드 차트를 생성할 수 없습니다.")
                    else:
                        # 최근 EPS, BPS 추출 (차트 제목용)
                        latest_eps = float(last_data['EPS']) if 'EPS' in available_cols and pd.notna(last_data['EPS']) else 0
                        latest_bps = float(last_data['BPS']) if 'BPS' in available_cols and pd.notna(last_data['BPS']) else 0
                        
                        # 가격과 펀더멘탈 데이터 병합 (필요한 컬럼만)
                        # 필요한 컬럼 중 존재하는 것만 선택
                        cols_to_use = [col for col in ['EPS', 'BPS', 'PER', 'PBR'] if col in df_fund_5y.columns]
                        
                        if not cols_to_use:
                            st.warning("PER/PBR 밴드 차트를 그릴 펀더멘탈 데이터가 부족합니다.")
                        else:
                            df_5y = pd.concat([df_price_5y['종가'], df_fund_5y[cols_to_use]], axis=1, join='inner')
                            
                            # 유효성 검사
                            if len(df_5y) < 20:
                                st.warning("PER/PBR 밴드 차트를 그릴 충분한 데이터가 없습니다.")
                            elif not ('PER' in df_5y.columns and 'EPS' in df_5y.columns) and not ('PBR' in df_5y.columns and 'BPS' in df_5y.columns):
                                st.warning("PER/PBR 데이터가 없어 밴드 차트를 생성할 수 없습니다.")
                            else:
                                # ============ 밸류에이션 밴드 차트 (df_5y가 비어있지 않은 경우에만 실행) ============
                                st.markdown("## 💰 밸류에이션 밴드 차트")
                                st.markdown("""
                        모든 주식에 같은 지표를 적용하기보다 산업 특성에 맞는 밴드를 활용하는 것이 효과적입니다.

                        • **PBR(주가순자산비율) 밴드**: 은행, 증권, 제조업 등 자산 규모가 중요한 산업에 유용하며, 특히 주가의 바닥 여부를 판단할 때 안전한 지표로 활용됩니다.

                        • **PER(주가수익비율) 밴드**: 꾸준한 이익을 내는 소비재나 플랫폼 기업에 적합하며, 주식의 추가 상승 여력을 확인하고자 할 때 유리합니다.

                        **아래 차트는 주가 저평가 구간에는 분홍색 영역 표시가 됩니다.**

                        <strong style="color:red;">최근 20일 안에 주가가 저평가 구간에 있었고 이동평균선 차트에서 상승 신호 나타났다면 좀 더 유의미한 매수 신호로 참고할 수 있습니다. 해당 종목의 향후 이익 모멘텀을 확인하고 업종의 특성 등을 고려해 판단해 주세요.</strong>
                        """, unsafe_allow_html=True)
                                
                                # ============ PER 밴드 차트 (PER, EPS 컬럼이 있고, 데이터가 충분한 경우) ============
                                if 'PER' in df_5y.columns and 'EPS' in df_5y.columns and len(df_5y.dropna(subset=['PER', 'EPS'])) >= 20:
                                    st.markdown("### PER 밴드 차트 (5년 데이터)")
                                    
                                    df_5y['PER_MA20'] = df_5y['PER'].rolling(window=20).mean()
                                    df_5y['PER_STD'] = df_5y['PER'].rolling(window=20).std()
                                    
                                    # PER 밴드 계산 (NaN 값 처리)
                                    df_5y['PER_Upper'] = df_5y['PER_MA20'] + (df_5y['PER_STD'] * 2)
                                    df_5y['PER_Lower'] = df_5y['PER_MA20'] - (df_5y['PER_STD'] * 2)
                                    
                                    # 주가로 환산 (각 시점의 EPS 사용)
                                    df_5y['Price_PER_Upper'] = df_5y['PER_Upper'] * df_5y['EPS']
                                    df_5y['Price_PER_Center'] = df_5y['PER_MA20'] * df_5y['EPS']
                                    df_5y['Price_PER_Lower'] = df_5y['PER_Lower'] * df_5y['EPS']
                                    
                                    # 밴드 데이터가 하나라도 있는지 확인
                                    if df_5y['Price_PER_Upper'].notna().any() or df_5y['Price_PER_Lower'].notna().any():
                                        # 주가가 환산된 PER 하한선 이하인 구간 찾기
                                        df_5y['Below_PER_Lower'] = df_5y['종가'] <= df_5y['Price_PER_Lower']
                                        
                                        # PER 밴드 차트 생성
                                        fig_per = go.Figure()
                                        
                                        # 상한선과 하한선 사이 영역 (회색 배경)
                                        fig_per.add_trace(
                                            go.Scatter(
                                                x=df_5y.index, y=df_5y['Price_PER_Upper'],
                                                fill=None, mode='lines', line_color='rgba(0,0,0,0)',
                                                showlegend=False
                                            )
                                        )
                                        fig_per.add_trace(
                                            go.Scatter(
                                                x=df_5y.index, y=df_5y['Price_PER_Lower'],
                                                fill='tonexty', mode='lines', line_color='rgba(0,0,0,0)',
                                                fillcolor='rgba(128,128,128,0.2)', showlegend=True, name='PER 밴드'
                                            )
                                        )
                                        
                                        # 주가가 PER 하한선 이하인 구간에 빨간 배경 추가
                                        per_below_sections = []
                                        in_section = False
                                        section_start = None
                                        
                                        # NaN을 False로 처리하여 순회
                                        for idx, is_below in df_5y['Below_PER_Lower'].fillna(False).items():
                                            if is_below and not in_section:
                                                section_start = idx
                                                in_section = True
                                            elif not is_below and in_section:
                                                per_below_sections.append((section_start, idx))
                                                in_section = False
                                        
                                        if in_section:
                                            per_below_sections.append((section_start, df_5y.index[-1]))
                                        
                                        for start, end in per_below_sections:
                                            fig_per.add_vrect(
                                                x0=start, x1=end,
                                                fillcolor="red", opacity=0.1, layer="below", line_width=0
                                            )
                                        
                                        # 선 추가
                                        fig_per.add_trace(
                                            go.Scatter(x=df_5y.index, y=df_5y['종가'], name='종가',
                                                      line=dict(color='black', width=2), mode='lines')
                                        )
                                        fig_per.add_trace(
                                            go.Scatter(x=df_5y.index, y=df_5y['Price_PER_Center'], name='중심선 (PER MA20)',
                                                      line=dict(color='blue', dash='dash'), mode='lines')
                                        )
                                        fig_per.add_trace(
                                            go.Scatter(x=df_5y.index, y=df_5y['Price_PER_Upper'], name='상한선 (PER MA20+2σ)',
                                                      line=dict(color='red', dash='dot'), mode='lines')
                                        )
                                        fig_per.add_trace(
                                            go.Scatter(x=df_5y.index, y=df_5y['Price_PER_Lower'], name='하한선 (PER MA20-2σ)',
                                                      line=dict(color='green', dash='dot'), mode='lines')
                                        )
                                        
                                        fig_per.update_layout(
                                            height=520,
                                            hovermode='x unified',
                                            title_text=f"PER 밴드 분석 (현재 EPS: ₩{int(latest_eps):,})",
                                            font=dict(family="Malgun Gothic", size=11),
                                            showlegend=True,
                                            margin=dict(l=80, r=50, t=80, b=80)
                                        )
                                        fig_per.update_yaxes(title_text="가격 (원)", tickformat=",.0f", showgrid=True, zeroline=False)
                                        fig_per.update_xaxes(title_text="날짜", tickformat='%Y/%m/%d', showgrid=True, zeroline=False)
                                        
                                        st.plotly_chart(fig_per, use_container_width=True)
                                    else:
                                        st.warning("PER 밴드 차트를 그릴 충분한 데이터가 없습니다.")
                                
                                # ============ PBR 밴드 차트 (PBR, BPS 컬럼이 있고, 데이터가 충분한 경우) ============
                                if 'PBR' in df_5y.columns and 'BPS' in df_5y.columns and len(df_5y.dropna(subset=['PBR', 'BPS'])) >= 20:
                                    st.markdown("##### PBR 밴드 차트 (5년 데이터)")
                                    
                                    df_5y['PBR_MA20'] = df_5y['PBR'].rolling(window=20).mean()
                                    df_5y['PBR_STD'] = df_5y['PBR'].rolling(window=20).std()
                                    
                                    # PBR 밴드 계산 (NaN 값 처리)
                                    df_5y['PBR_Upper'] = df_5y['PBR_MA20'] + (df_5y['PBR_STD'] * 2)
                                    df_5y['PBR_Lower'] = df_5y['PBR_MA20'] - (df_5y['PBR_STD'] * 2)
                                    
                                    # 주가로 환산 (각 시점의 BPS 사용)
                                    df_5y['Price_PBR_Upper'] = df_5y['PBR_Upper'] * df_5y['BPS']
                                    df_5y['Price_PBR_Center'] = df_5y['PBR_MA20'] * df_5y['BPS']
                                    df_5y['Price_PBR_Lower'] = df_5y['PBR_Lower'] * df_5y['BPS']
                                    
                                    # 밴드 데이터가 하나라도 있는지 확인
                                    if df_5y['Price_PBR_Upper'].notna().any() or df_5y['Price_PBR_Lower'].notna().any():
                                        # 주가가 환산된 PBR 하한선 이하인 구간 찾기
                                        df_5y['Below_PBR_Lower'] = df_5y['종가'] <= df_5y['Price_PBR_Lower']
                                        
                                        # PBR 밴드 차트 생성
                                        fig_pbr = go.Figure()
                                        
                                        # 상한선과 하한선 사이 영역 (회색 배경)
                                        fig_pbr.add_trace(
                                            go.Scatter(
                                                x=df_5y.index, y=df_5y['Price_PBR_Upper'],
                                                fill=None, mode='lines', line_color='rgba(0,0,0,0)',
                                                showlegend=False
                                            )
                                        )
                                        fig_pbr.add_trace(
                                            go.Scatter(
                                                x=df_5y.index, y=df_5y['Price_PBR_Lower'],
                                                fill='tonexty', mode='lines', line_color='rgba(0,0,0,0)',
                                                fillcolor='rgba(128,128,128,0.2)', showlegend=True, name='PBR 밴드'
                                            )
                                        )
                                        
                                        # 주가가 PBR 하한선 이하인 구간에 빨간 배경 추가
                                        pbr_below_sections = []
                                        in_section = False
                                        section_start = None
                                        
                                        # NaN을 False로 처리하여 순회
                                        for idx, is_below in df_5y['Below_PBR_Lower'].fillna(False).items():
                                            if is_below and not in_section:
                                                section_start = idx
                                                in_section = True
                                            elif not is_below and in_section:
                                                pbr_below_sections.append((section_start, idx))
                                                in_section = False
                                        
                                        if in_section:
                                            pbr_below_sections.append((section_start, df_5y.index[-1]))
                                        
                                        for start, end in pbr_below_sections:
                                            fig_pbr.add_vrect(
                                                x0=start, x1=end,
                                                fillcolor="red", opacity=0.1, layer="below", line_width=0
                                            )
                                        
                                        # 선 추가
                                        fig_pbr.add_trace(
                                            go.Scatter(x=df_5y.index, y=df_5y['종가'], name='종가',
                                                      line=dict(color='black', width=2), mode='lines')
                                        )
                                        fig_pbr.add_trace(
                                            go.Scatter(x=df_5y.index, y=df_5y['Price_PBR_Center'], name='중심선 (PBR MA20)',
                                                      line=dict(color='blue', dash='dash'), mode='lines')
                                        )
                                        fig_pbr.add_trace(
                                            go.Scatter(x=df_5y.index, y=df_5y['Price_PBR_Upper'], name='상한선 (PBR MA20+2σ)',
                                                      line=dict(color='red', dash='dot'), mode='lines')
                                        )
                                        fig_pbr.add_trace(
                                            go.Scatter(x=df_5y.index, y=df_5y['Price_PBR_Lower'], name='하한선 (PBR MA20-2σ)',
                                                      line=dict(color='green', dash='dot'), mode='lines')
                                        )
                                        
                                        fig_pbr.update_layout(
                                            height=520,
                                            hovermode='x unified',
                                            title_text=f"PBR 밴드 분석 (현재 BPS: ₩{int(latest_bps):,})",
                                            font=dict(family="Malgun Gothic", size=11),
                                            showlegend=True,
                                            margin=dict(l=80, r=50, t=80, b=80)
                                        )
                                        fig_pbr.update_yaxes(title_text="가격 (원)", tickformat=",.0f", showgrid=True, zeroline=False)
                                        fig_pbr.update_xaxes(title_text="날짜", tickformat='%Y/%m/%d', showgrid=True, zeroline=False)
                                        
                                        st.plotly_chart(fig_pbr, use_container_width=True)
                                    else:
                                        st.warning("PBR 밴드 차트를 그릴 충분한 데이터가 없습니다.")
                
                except Exception as e:
                    st.warning(f"5년 데이터 밴드 차트 생성 중 오류 발생: {e}")

            # 데이터 표 표시
            st.divider()
            st.markdown("#### 📄 계산 결과 데이터")

            with st.expander("이동평균선 차트 데이터"):
                ma_df = df_price[['종가']].copy()
                ma_df['5일 MA'] = df_price['종가'].rolling(window=5).mean()
                ma_df['20일 MA'] = df_price['종가'].rolling(window=20).mean()
                ma_df['60일 MA'] = df_price['종가'].rolling(window=60).mean()
                st.dataframe(ma_df.sort_index(ascending=False), use_container_width=True)

            # 펀더멘탈 데이터가 있고, df_5y가 비어있지 않으며 밴드 차트 계산이 수행되었을 경우에만 데이터 표시
            if has_fundamental_data and not df_5y.empty and 'Price_PER_Upper' in df_5y.columns:
                with st.expander("PER 밴드차트 데이터"):
                    display_cols = [col for col in ['종가', 'EPS', 'PER', 'PER_MA20', 'Price_PER_Upper', 'Price_PER_Center', 'Price_PER_Lower'] if col in df_5y.columns]
                    st.dataframe(df_5y[display_cols].dropna(subset=['Price_PER_Upper', 'Price_PER_Lower']).sort_index(ascending=False), use_container_width=True)

            if has_fundamental_data and not df_5y.empty and 'Price_PBR_Upper' in df_5y.columns:
                with st.expander("PBR 밴드차트 데이터"):
                    display_cols = [col for col in ['종가', 'BPS', 'PBR', 'PBR_MA20', 'Price_PBR_Upper', 'Price_PBR_Center', 'Price_PBR_Lower'] if col in df_5y.columns]
                    st.dataframe(df_5y[display_cols].dropna(subset=['Price_PBR_Upper', 'Price_PBR_Lower']).sort_index(ascending=False), use_container_width=True)

        except Exception as e:
            st.error(f"데이터를 가져오는데 실패했습니다. 종목명을 확인해주세요. 에러: {e}")
else:
    st.info("왼쪽 사이드바에서 종목을 선택하고 '데이터 불러오기' 버튼을 눌러주세요.")