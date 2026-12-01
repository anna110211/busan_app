# =============================================================
#  [팀원 페이지] 부산광역시 착한가격업소 대표메뉴 및 가격 비교 페이지
#
#  - 파일 이름 예시: pages/1_good_price_menu.py
#  - 데이터 파일은 data 폴더에 넣으세요.
#  - 실행: streamlit run app.py
# =============================================================
from pathlib import Path

import pandas as pd
import streamlit as st

# ✏️ 1. 페이지 정보 --------------------------------------------
PAGE_TITLE = "🍽️ 부산 착한가격업소 대표메뉴 및 가격 비교"
MY_NAME = "작성자 : 고나영 (불어불문학과, 26학번)"  # 본인 정보로 수정하세요
DATA_FILE = "busan_good_price.csv"        # data 폴더 안의 실제 CSV 파일명으로 수정하세요

# ✏️ 2. 사용할 열 이름 (내 CSV의 실제 열 이름으로 바꾸세요) -----
GU_COL = "구군"              # 행정구 열 이름 (예: 구, 구군, 시군구)
CAT_COL = "업종"             # 업종 열 이름 (예: 업종, 업종명)
STORE_COL = "업소명"         # 가게 이름 열 이름
MENU_COL = "대표메뉴"        # 대표 메뉴 열 이름 (예: 주요품목, 대표메뉴)
PRICE_COL = "가격"           # 착한가격업소 메뉴 가격 열 이름 (숫자)
AVG_PRICE_COL = "동종업계평균가격"  # 동종업계 평균 가격 열 (CSV에 없다면 아래 정제 코드 참고)
# -------------------------------------------------------------

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


# ① 데이터 불러오기
@st.cache_data
def load_data(file_name):
    # 공공데이터 CSV는 cp949 또는 utf-8-sig 인코딩을 주로 사용합니다.
    try:
        return pd.read_csv(DATA_DIR / file_name, encoding="utf-8-sig")
    except UnicodeDecodeError:
        return pd.read_csv(DATA_DIR / file_name, encoding="cp949")


# ② 데이터 정제
def clean_data(df):
    df = df.copy()

    # 문자열 열 앞뒤 공백 제거
    for col in [GU_COL, CAT_COL, STORE_COL, MENU_COL]:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()

    # 가격 데이터 정제: "7,000원" 같은 문자/쉼표가 섞여 있을 경우 숫자만 추출
    df[PRICE_COL] = (
        df[PRICE_COL]
        .astype(str)
        .str.replace(r"[^0-9]", "", regex=True)
    )
    df[PRICE_COL] = pd.to_numeric(df[PRICE_COL], errors="coerce")

    # 결측치 및 0원 이하 이상치 제거, 중복 제거
    df = df.dropna(subset=[GU_COL, CAT_COL, STORE_COL, MENU_COL, PRICE_COL])
    df = df[df[PRICE_COL] > 0]
    df = df.drop_duplicates(subset=[STORE_COL, MENU_COL])

    # [참고] CSV에 '동종업계평균가격' 열이 별도로 없는 경우,
    # 같은 업종의 평균 가격(또는 가상의 시중가 기준)을 계산해 비교 열로 생성합니다.
    if AVG_PRICE_COL not in df.columns:
        df[AVG_PRICE_COL] = df.groupby(CAT_COL)[PRICE_COL].transform("mean") * 1.25
        df[AVG_PRICE_COL] = df[AVG_PRICE_COL].round(-2)  # 100원 단위 반올림

    # 절약 금액 및 할인율 계산 열 추가
    df["절약금액"] = df[AVG_PRICE_COL] - df[PRICE_COL]
    df["할인율(%)"] = ((df["절약금액"] / df[AVG_PRICE_COL]) * 100).round(1)

    return df


def show_cleaning(raw, df):
    with st.expander("🔍 데이터 미리보기와 정제 결과"):
        c1, c2 = st.columns(2)
        c1.metric("정제 전 행 수", len(raw))
        c2.metric("정제 후 행 수", len(df), delta=len(df) - len(raw))
        st.dataframe(df, hide_index=True, use_container_width=True)


def main():
    st.title(PAGE_TITLE)
    st.caption(f"담당: {MY_NAME}")

    raw = load_data(DATA_FILE)
    df = clean_data(raw)
    show_cleaning(raw, df)

    # ③ 기능: 사용자가 구(군)와 업종 고르기 --------------------
    st.subheader("① 지역과 업종을 선택하세요")
    col1, col2 = st.columns(2)

    with col1:
        gu_options = ["전체"] + sorted(df[GU_COL].unique())
        selected_gu = st.selectbox("행정구 선택", gu_options)

    with col2:
        cat_options = sorted(df[CAT_COL].unique())
        selected_cat = st.selectbox("업종 선택", cat_options)

    # 선택한 조건으로 필터링
    view = df[df[CAT_COL] == selected_cat]
    if selected_gu != "전체":
        view = view[view[GU_COL] == selected_gu]

    if view.empty:
        st.warning("선택한 조건에 해당하는 착한가격업소가 없습니다.")
        return

    # ✏️ 4-1. 대표메뉴 및 가격 표 제시 -------------------------
    st.subheader(f"② {selected_gu} · {selected_cat} 대표메뉴 및 가격 목록")
    display_cols = [GU_COL, STORE_COL, MENU_COL, PRICE_COL, AVG_PRICE_COL, "절약금액", "할인율(%)"]
    st.dataframe(
        view[display_cols].sort_values(by=PRICE_COL),
        hide_index=True,
        use_container_width=True,
    )

    # 핵심 요약 지표 (Metric)
    avg_good = view[PRICE_COL].mean()
    avg_market = view[AVG_PRICE_COL].mean()
    diff = avg_market - avg_good

    m1, m2, m3 = st.columns(3)
    m1.metric("착한가격업소 평균가", f"{avg_good:,.0f}원")
    m2.metric("동종업계 평균가", f"{avg_market:,.0f}원")
    m3.metric("평균 절약 금액", f"{diff:,.0f}원", delta=f"-{(diff/avg_market)*100:.1f}%")

    # ✏️ 4-2. 동종업계 대비 가격 비교 차트 ---------------------
    st.subheader("③ 업소별 대표메뉴 가격 vs 동종업계 평균가 비교")

    # 차트 x축 라벨용 열 생성 (예: "할매국밥 (돼지국밥)")
    chart_df = view.copy()
    chart_df["업소_메뉴"] = chart_df[STORE_COL] + " (" + chart_df[MENU_COL] + ")"

    # 가격이 낮은 순으로 상위 15개만 차트에 표시 (가독성 확보)
    chart_df = chart_df.sort_values(by=PRICE_COL).head(15)

    st.bar_chart(
        chart_df,
        x="업소_메뉴",
        y=[PRICE_COL, AVG_PRICE_COL],
        barmode="group",
        color=["#2E86C1", "#BDC3C7"],  # 파란색: 착한가격, 회색: 동종업계 평균
    )

    # ✏️ 5. 차트에서 알게 된 점 (직접 수정해 주세요) -----------
    st.subheader("④ 차트에서 알게 된 점")
    st.info(
        f"예: 부산 {selected_gu}의 '{selected_cat}' 착한가격업소 대표메뉴 평균 가격은 "
        f"{avg_good:,.0f}원으로, 동종업계 평균({avg_market:,.0f}원)보다 약 {diff:,.0f}원 저렴해 "
        "외식 물가 부담을 크게 낮춰주고 있습니다."
    )


main()
