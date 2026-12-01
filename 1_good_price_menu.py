import io
import pandas as pd
import streamlit as st

# 1. 페이지 정보
PAGE_TITLE = "🍽️ 부산 착한가격업소 대표메뉴 및 가격 비교"
MY_NAME = "작성자 : 고나영(불어불문학과, 26학번)"

GU_COL = "구군"
CAT_COL = "업종"
STORE_COL = "업소명"
MENU_COL = "대표메뉴"
PRICE_COL = "가격"
AVG_PRICE_COL = "동종업계평균가격"

# CSV 데이터를 코드 안에 직접 내장 (파일 경로 에러 원천 차단)
CSV_DATA = """구군,업종,업소명,대표메뉴,가격,동종업계평균가격
해운대구,한식,해운대할매국밥,돼지국밥,7000,9500
해운대구,중식,청해루,짜장면,5500,7500
해운대구,이미용업,바다미용실,성인커트,10000,15000
부산진구,한식,서면손칼국수,손칼국수,6000,8500
부산진구,분식,전포김밥천국,야채김밥,3000,4500
부산진구,중식,만리장성,짬뽕,7000,9000
사하구,한식,하단밀면,물밀면,6500,8500
사하구,세탁업,괴정크린세탁,양복한벌드라이,7000,11000
동래구,한식,동래파전집,해물파전,10000,15000
동래구,일식,온천초밥,모둠초밥(10p),11000,15000
남구,한식,대연동콩나물국밥,콩나물국밥,6000,8000
남구,카페,부경로스터리,아메리카노,2000,4500
수영구,한식,광안리회덮밥,회덮밥,9000,13000
수영구,분식,수영떡볶이,쌀떡볶이,3500,5000
중구,한식,남포동순두부,해물순두부찌개,7000,9500
중구,중식,차이나반점,탕수육(소),12000,17000
영도구,한식,흰여울보리밥,보리밥정식,7000,9500
금정구,한식,부산대제육볶음,제육덮밥,6500,9000
금정구,이미용업,장전헤어샵,성인커트,9000,15000
연제구,한식,연산동김치찌개,돼지김치찌개,7500,9500
  해운대구 , 한식 , 해운대할매국밥 , 돼지국밥 , 7000 , 9500
사상구,한식,사상백반집,가정식백반,,9000"""


@st.cache_data
def load_data():
    return pd.read_csv(io.StringIO(CSV_DATA))


def clean_data(df):
    df = df.copy()
    for col in [GU_COL, CAT_COL, STORE_COL, MENU_COL]:
        df[col] = df[col].astype(str).str.strip()

    df[PRICE_COL] = pd.to_numeric(df[PRICE_COL], errors="coerce")
    df = df.dropna(subset=[GU_COL, CAT_COL, STORE_COL, MENU_COL, PRICE_COL])
    df = df[df[PRICE_COL] > 0]
    df = df.drop_duplicates(subset=[STORE_COL, MENU_COL])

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

    raw = load_data()
    df = clean_data(raw)
    show_cleaning(raw, df)

    st.subheader("① 지역과 업종을 선택하세요")
    col1, col2 = st.columns(2)
    with col1:
        gu_options = ["전체"] + sorted(df[GU_COL].unique())
        selected_gu = st.selectbox("행정구 선택", gu_options)
    with col2:
        cat_options = sorted(df[CAT_COL].unique())
        selected_cat = st.selectbox("업종 선택", cat_options)

    view = df[df[CAT_COL] == selected_cat]
    if selected_gu != "전체":
        view = view[view[GU_COL] == selected_gu]

    if view.empty:
        st.warning("선택한 조건에 해당하는 착한가격업소가 없습니다.")
        return

    st.subheader(f"② {selected_gu} · {selected_cat} 대표메뉴 및 가격 목록")
    display_cols = [GU_COL, STORE_COL, MENU_COL, PRICE_COL, AVG_PRICE_COL, "절약금액", "할인율(%)"]
    st.dataframe(
        view[display_cols].sort_values(by=PRICE_COL),
        hide_index=True,
        use_container_width=True,
    )

    avg_good = view[PRICE_COL].mean()
    avg_market = view[AVG_PRICE_COL].mean()
    diff = avg_market - avg_good

    m1, m2, m3 = st.columns(3)
    m1.metric("착한가격업소 평균가", f"{avg_good:,.0f}원")
    m2.metric("동종업계 평균가", f"{avg_market:,.0f}원")
    m3.metric("평균 절약 금액", f"{diff:,.0f}원", delta=f"-{(diff/avg_market)*100:.1f}%")

    st.subheader("③ 업소별 대표메뉴 가격 vs 동종업계 평균가 비교")
    chart_df = view.copy()
    chart_df["업소_메뉴"] = chart_df[STORE_COL] + " (" + chart_df[MENU_COL] + ")"
    chart_df = chart_df.sort_values(by=PRICE_COL).head(15)

    st.bar_chart(
        chart_df,
        x="업소_메뉴",
        y=[PRICE_COL, AVG_PRICE_COL],
        barmode="group",
        color=["#2E86C1", "#BDC3C7"],
    )

    st.subheader("④ 차트에서 알게 된 점")
    st.info(
        f"부산 {selected_gu}의 '{selected_cat}' 착한가격업소 대표메뉴 평균 가격은 "
        f"{avg_good:,.0f}원으로, 동종업계 평균({avg_market:,.0f}원)보다 약 {diff:,.0f}원 저렴해 "
        "외식 물가 부담을 크게 낮춰주고 있습니다."
    )


main()
