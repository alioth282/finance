
import re
import requests
import pandas as pd
import OpenDartReader

# -----------------------------
# 설정값
# -----------------------------
API_KEY = 'fe51ba01e639a03166d4a0c9285d60c29a6e41ad'
TICKER = "005930"  # 삼성전자 (LG에너지솔루션은 상장 기간이 짧아 데이터가 부족할 수 있음)

# [수정] 조회 기간을 현재 날짜 기준으로 동적으로 설정
today = pd.to_datetime("today")
END_DATE = today.strftime("%Y%m%d")
START_DATE = (today - pd.DateOffset(months=60)).strftime("%Y%m%d")

# -----------------------------
# OpenDartReader 객체 생성
# -----------------------------
dart = OpenDartReader(API_KEY)

# -----------------------------
# 종목코드 -> corp_code 변환
# -----------------------------
corp_code = dart.find_corp_code(TICKER)
print(f"종목코드: {TICKER}, corp_code: {corp_code}")

# -----------------------------
# 보고서명에서 사업연도 / 보고서코드 추출
# 예:
#   분기보고서 (2025.03) -> 11013
#   반기보고서 (2025.06) -> 11012
#   분기보고서 (2025.09) -> 11014
#   사업보고서 (2025.12) -> 11011
# -----------------------------
def parse_report_info(report_nm: str):
    m = re.search(r"\((\d{4})\.(\d{2})\)", report_nm)
    if not m:
        return None, None

    bsns_year = int(m.group(1))
    month = int(m.group(2))

    month_to_reprt = {
        3: "11013",   # 1분기보고서
        6: "11012",   # 반기보고서
        9: "11014",   # 3분기보고서
        12: "11011",  # 사업보고서
    }

    reprt_code = month_to_reprt.get(month)
    return bsns_year, reprt_code

# -----------------------------
# 숫자 문자열 정리
# -----------------------------
def to_number(x):
    if pd.isna(x):
        return None
    s = str(x).replace(",", "").strip()
    if s in ("", "-", "nan", "None"):
        return None
    try:
        return float(s)
    except ValueError:
        return None

# -----------------------------
# 1) 사용자가 지정한 기간(START_DATE)보다 1년 더 이전의 사업보고서를 포함하기 위해
#    조회 시작일을 START_DATE에서 1년 전으로 설정합니다.
# -----------------------------
search_start_date = (pd.to_datetime(START_DATE) - pd.DateOffset(years=1)).strftime("%Y%m%d")

reports = dart.list(TICKER, start=search_start_date, end=END_DATE, kind="A")

# [수정] reports가 None일 경우 빈 DataFrame으로 초기화하여 에러 방지
if reports is None:
    reports = pd.DataFrame()

if reports.empty:
    raise ValueError(f"지정된 기간({search_start_date}~{END_DATE})에 '{TICKER}'의 정기보고서를 찾지 못했습니다.")

# 최종보고서만 사용 가능한 경우를 우선 고려
if "report_nm" not in reports.columns:
    raise ValueError("공시 목록 형식이 예상과 다릅니다.")

# [수정] 사업보고서 외 분기/반기 보고서도 포함하여 더 많은 데이터 포인트를 확보합니다.
# parse_report_info 함수가 (YYYY.MM) 형식의 정기보고서만 필터링하므로 안전합니다.

# 공시일 기준 정렬
reports["rcept_dt"] = pd.to_datetime(reports["rcept_dt"])
reports = reports.sort_values("rcept_dt").drop_duplicates(subset=["report_nm", "rcept_dt"])

# -----------------------------
# 2) 각 보고서마다 EPS/BPS 조회
# -----------------------------
rows = []

for _, rpt in reports.iterrows():
    report_nm = rpt["report_nm"]
    rcept_dt = rpt["rcept_dt"]

    bsns_year, reprt_code = parse_report_info(report_nm)
    if not bsns_year or not reprt_code:
        continue

    eps_val = None
    bps_val = None

    # --- 데이터 수집: finstate, alotMatter, stockTotqySttus ---
    df_finstate = None
    df_alot = None
    df_stock_qty = None

    try: # 재무제표 API
        df_finstate = dart.finstate(corp_code, bsns_year, reprt_code)
    except Exception: pass

    try: # 배당 API
        url = "https://opendart.fss.or.kr/api/alotMatter.json"
        params = {
            "crtfc_key": API_KEY,
            "corp_code": corp_code,
            "bsns_year": str(bsns_year),
            "reprt_code": reprt_code,
        }
        res = requests.get(url, params=params, timeout=10)
        data = res.json()
        if data.get("status") == "000":
            df_alot = pd.DataFrame(data.get("list", []))
    except Exception: pass

    # [개선] 주식총수 현황 API: BPS 계산의 핵심인 '발행주식총수'를 가장 정확하게 가져오기 위함
    try:
        url_qty = "https://opendart.fss.or.kr/api/stockTotqySttus.json"
        params_qty = {
            "crtfc_key": API_KEY,
            "corp_code": corp_code,
            "bsns_year": str(bsns_year),
            "reprt_code": reprt_code,
        }
        res_qty = requests.get(url_qty, params=params_qty, timeout=10)
        data_qty = res_qty.json()
        if data_qty.get("status") == "000":
            df_stock_qty = pd.DataFrame(data_qty.get("list", []))
    except Exception: pass

    # --- EPS 처리 (finstate 우선, alotMatter 보완) ---
    if df_finstate is not None:
        eps_rows = df_finstate[df_finstate['account_nm'].str.contains('주당순이익', na=False)]
        if not eps_rows.empty:
            eps_val = to_number(eps_rows.iloc[0]['thstrm_amount'])
    
    if eps_val is None and df_alot is not None:
        eps_row = df_alot[df_alot['se'].str.contains('주당순이익', na=False)]
        if not eps_row.empty:
            eps_val = to_number(eps_row.iloc[0]['thstrm'])

    # --- BPS 처리 (계산 우선, 직접 조회 보완) ---
    # 1. BPS 계산 시도: BPS = 자본총계 / 발행주식총수
    total_equity = None
    total_shares = None

    # 자본총계 가져오기 (from finstate)
    if df_finstate is not None:
        # [개선] 자본총계 조회 로직 강화
        # 1. 연결재무제표(CFS)에서 지배주주지분을 우선적으로 찾습니다.
        cfs_df = df_finstate[df_finstate['fs_div'] == 'CFS']
        if not cfs_df.empty:
            # 1-1. '지배기업 소유주지분' 항목이 있으면 직접 사용 (가장 정확)
            owner_equity_rows = cfs_df[cfs_df['account_nm'].str.contains(r'지배기업.*소유주', na=False, regex=True)]
            if not owner_equity_rows.empty:
                total_equity = to_number(owner_equity_rows.iloc[0]['thstrm_amount'])
            
            # 1-2. 위 항목이 없을 경우, '자본총계 - 비지배지분'으로 계산
            if total_equity is None:
                cfs_total_equity_row = cfs_df[cfs_df['account_nm'] == '자본총계']
                if not cfs_total_equity_row.empty:
                    cfs_total_equity = to_number(cfs_total_equity_row.iloc[0]['thstrm_amount'])
                    if cfs_total_equity is not None:
                        # '비지배지분'이 있으면 빼주고, 없으면 0으로 처리하여 지배주주지분을 계산합니다.
                        cfs_nci_row = cfs_df[cfs_df['account_nm'] == '비지배지분']
                        cfs_nci = 0
                        if not cfs_nci_row.empty:
                            nci_val = to_number(cfs_nci_row.iloc[0]['thstrm_amount'])
                            if nci_val is not None:
                                cfs_nci = nci_val
                        total_equity = cfs_total_equity - cfs_nci

        # 2. 연결재무제표에서 값을 구하지 못했을 경우, 개별/별도재무제표(OFS)의 '자본총계'를 사용합니다.
        if total_equity is None:
            ofs_df = df_finstate[df_finstate['fs_div'] == 'OFS']
            if not ofs_df.empty:
                equity_rows = ofs_df[ofs_df['account_nm'] == '자본총계']
                if not equity_rows.empty:
                    total_equity = to_number(equity_rows.iloc[0]['thstrm_amount'])

    # [개선] 발행주식총수 가져오기 (stockTotqySttus 우선, alotMatter 보완)
    # 1-1. 주식총수 API에서 조회 (가장 정확)
    if df_stock_qty is not None:
        # [수정] 유통주식수를 보통주와 우선주의 합으로 계산합니다.
        # '합계' 행을 제외한 모든 주식 종류의 '유통주식수(distb_stock_co)'를 더합니다.
        shares_to_sum = df_stock_qty[~df_stock_qty['se'].str.contains('합계', na=False)]
        if not shares_to_sum.empty:
            total_shares_val = shares_to_sum['distb_stock_co'].apply(to_number).sum()
            if total_shares_val > 0:
                total_shares = total_shares_val

    # 1-2. 주식총수 API에서 못가져왔으면 배당 API에서 시도 (대체)
    if total_shares is None and df_alot is not None:
        # [수정] 배당 API에서도 보통주와 우선주 발행주식총수를 합산합니다.
        share_rows = df_alot[df_alot['se'].str.contains(r'발행주식총수', na=False)]
        if not share_rows.empty:
            # '합계'가 포함되지 않은 모든 발행주식총수 행의 값을 숫자로 변환하여 합산
            shares_to_sum_alot = share_rows[~share_rows['se'].str.contains('합계', na=False)]
            total_shares_val = shares_to_sum_alot['thstrm'].apply(to_number).sum()
            if total_shares_val > 0:
                total_shares = total_shares_val

    # 1-3. 재무제표 API에서 '가중평균유통보통주식수' 조회 (최후의 보루)
    if total_shares is None and df_finstate is not None:
        # [수정] 재무제표에서도 가중평균유통보통주식수와 우선주식수를 합산합니다.
        share_rows = df_finstate[df_finstate['account_nm'].str.contains(r'가중평균유통.*주식수', na=False, regex=True)]
        # '지배지분'이나 '종합' 같은 합계 성격의 항목은 제외
        share_rows = share_rows[~share_rows['account_nm'].str.contains(r'지배|종합', na=False)]

        if not share_rows.empty:
            # 연결재무제표(CFS) 우선
            cfs_shares = share_rows[share_rows['fs_div'] == 'CFS']
            if not cfs_shares.empty:
                total_shares_val = cfs_shares['thstrm_amount'].apply(to_number).sum()
                if total_shares_val > 0:
                    total_shares = total_shares_val

            # CFS에서 값을 못 구했으면 OFS에서 시도
            if total_shares is None:
                ofs_shares = share_rows[share_rows['fs_div'] == 'OFS']
                if not ofs_shares.empty:
                    total_shares_val = ofs_shares['thstrm_amount'].apply(to_number).sum()
                    if total_shares_val > 0:
                        total_shares = total_shares_val

    if total_equity is not None and total_shares is not None and total_shares > 0:
        bps_val = total_equity / total_shares

    # 2. 계산 실패 시, alotMatter에서 직접 조회
    if bps_val is None and df_alot is not None:
        bps_row = df_alot[df_alot['se'].str.contains(r'주당\s*순자산|BPS', case=False, regex=True, na=False)]
        if not bps_row.empty:
            bps_val = to_number(bps_row.iloc[0]['thstrm'])

    # 3. 최종적으로 주요지표 API에서 조회
    if bps_val is None:
        try:
            url_idx = "https://opendart.fss.or.kr/api/fnlttSinglIndx.json"
            for idx_code in ["M210000", "M220000"]:
                if bps_val is not None: break
                params_idx = {"crtfc_key": API_KEY, "corp_code": corp_code, "bsns_year": str(bsns_year), "reprt_code": reprt_code, "idx_cl_code": idx_code}
                res_idx = requests.get(url_idx, params=params_idx, timeout=5)
                data_idx = res_idx.json()
                if data_idx.get("status") == "000":
                    for item in data_idx.get("list", []):
                        idx_nm = item.get("idx_nm", "")
                        if "주당순자산" in idx_nm or "BPS" in idx_nm:
                            bps_val = to_number(item.get("idx_val"))
                            break
        except Exception:
            pass

    rows.append({
        "공시일": rcept_dt,
        "보고서명": report_nm,
        "사업연도": bsns_year,
        "보고서코드": reprt_code,
        "EPS": eps_val,
        "BPS": bps_val,
        "지배주주지분": total_equity,
        "유통주식수": total_shares,
    })

disclosure_df = pd.DataFrame(rows).sort_values("공시일").reset_index(drop=True)

if disclosure_df.empty:
    raise ValueError("EPS/BPS 데이터를 찾지 못했습니다. 공시 시점 또는 지표명이 달라졌을 수 있습니다.")

# [수정] 조회된 모든 정기보고서(분기/반기/사업)의 결과를 출력합니다.
print("\n[정기보고서 기준 EPS/BPS]")
print(disclosure_df)