import os
import time
import requests
import pandas as pd
from datetime import datetime, timedelta


# [수정] 개별 종목 시세 조회에 더 적합하고 빠른 API로 변경
KOSPI_INDIV_INFO_URL = "https://data-dbg.krx.co.kr/svc/apis/sto/stk_bydd_info"
def get_kospi_daily_trade(
    ticker: str,
    start_date: str,
    end_date: str,
    auth_key: str,
) -> pd.DataFrame:
    """
    KRX OpenAPI(유가증권 일별매매정보)로
    종목코드(ticker)와 기간(start_date~end_date)을 받아
    일자, 종가, 대비, 등락률, 시가, 고가, 저가, 거래량, 거래대금 DataFrame을 반환합니다.

    - ticker: '373220' (6자리)
    - start_date, end_date: 'YYYYMMDD'
    - auth_key: KRX OpenAPI 인증키(헤더 AUTH_KEY)
    """

    ticker = str(ticker).zfill(6)

    headers = {"AUTH_KEY": auth_key}
    # [수정] API 변경에 따라 sleep_sec 파라미터는 더 이상 필요하지 않습니다.
    params = {
        "isu_cd": ticker,
        "strt_dd": start_date,
        "end_dd": end_date,
    }
    
    # [수정] 반복문 없이 단 한 번의 API 요청으로 모든 기간의 데이터를 가져옵니다.
    print(f"KRX API 요청: 종목({ticker}), 기간({start_date}~{end_date})")
    r = requests.get(KOSPI_INDIV_INFO_URL, headers=headers, params=params, timeout=30)
    
    # [수정] 404 에러를 별도로 처리하여 사용자에게 친절한 메시지 제공
    # 미래 날짜 조회 등 유효하지 않은 요청 시 404가 발생할 수 있습니다.
    if r.status_code == 404:
        print("\n[오류] 404 Not Found: 요청한 기간에 대한 데이터를 찾을 수 없습니다. 존재하지 않는 미래 날짜를 조회하는지 확인해주세요.")
        return pd.DataFrame() # 빈 데이터프레임 반환

    if r.status_code == 401:
        raise PermissionError(
            "401 Unauthorized: KRX OpenAPI 인증키가 없거나, 해당 API 이용신청/승인이 안 된 상태일 수 있습니다."
        )
    r.raise_for_status()
    
    j = r.json()
    rows = j.get("OutBlock_1", [])
    df = pd.DataFrame(rows)
    
    if df.empty:
        print("\n지정된 기간에 조회된 데이터가 없습니다.")
        return df

    # [수정] API 응답에 맞춰 컬럼명을 표준화하고 데이터를 처리합니다.
    rename_map = {
        "stk_bsop_date": "일자",
        "stk_clpr": "종가",
        "stk_oprc": "시가",
        "stk_hgpr": "고가",
        "stk_lwpr": "저가",
        "acml_vol": "거래량",
        "acml_tr_pbmn": "거래대금",
        "fluc_rt": "등락률",
    }
    df = df.rename(columns=rename_map)
    
    numeric_cols = ["종가", "시가", "고가", "저가", "거래량", "거래대금", "등락률"]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col].str.replace(',', ''), errors='coerce')

    df["일자"] = pd.to_datetime(df["일자"], format="%Y%m%d")
    df = df.sort_values("일자").reset_index(drop=True)
    df['대비'] = df['종가'].diff() # '대비' 컬럼 계산

    final_cols = ["일자", "종가", "대비", "등락률", "시가", "고가", "저가", "거래량", "거래대금"]
    df = df[final_cols]
    return df


# =========================
# 실행 예시 (요청하신 값)
# =========================
if __name__ == "__main__":
    # 방법 1) 환경변수로 인증키 관리(추천)
    # Windows(PowerShell): setx KRX_AUTH_KEY "내키"
    # macOS/Linux: export KRX_AUTH_KEY="내키"
    AUTH_KEY = os.getenv("KRX_AUTH_KEY", "").strip()

    if not AUTH_KEY:
        raise ValueError(
            "KRX 인증키가 없습니다. 환경변수 'KRX_AUTH_KEY'를 설정해주세요.\n"
            "예시 (Windows PowerShell): setx KRX_AUTH_KEY \"YOUR_API_KEY\"\n"
            "예시 (macOS/Linux): export KRX_AUTH_KEY=\"YOUR_API_KEY\""
        )

    # 최근 10일간의 데이터를 조회하도록 예시 날짜를 수정합니다.
    # 이렇게 하면 개선된 코드의 성능 향상을 더 명확하게 체감할 수 있습니다.
    today = datetime.now()
    start_date_str = (today - timedelta(days=10)).strftime("%Y%m%d")
    end_date_str = today.strftime("%Y%m%d")

    print(f"LG에너지솔루션(373220) 주가 조회를 시작합니다.")

    df = get_kospi_daily_trade(
        ticker="373220", # LG에너지솔루션
        start_date=start_date_str,
        end_date=end_date_str,
        auth_key=AUTH_KEY,
    )

    print("\n--- 최종 결과 ---")
    print(df)