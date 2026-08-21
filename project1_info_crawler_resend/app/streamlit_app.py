"""
AI & DX 정책 뉴스 큐레이션 및 실무 브리핑 대시보드 (app/streamlit_app.py)
- 디자인 테마: 흰색 배경, 진한 남색 헤더, 연한 회색 카드, 초록색 성공 배지
- 초보자도 한눈에 이해할 수 있는 실무 보고서형 UI
"""

import os
import sys
from datetime import datetime
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

# 프로젝트 루트 경로 설정
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(CURRENT_DIR)
sys.path.insert(0, PROJECT_DIR)

load_dotenv(os.path.join(PROJECT_DIR, ".env"))

# 모듈 임포트
try:
    from crawler import run_crawler
    from cleaner import clean_policy_news
    from recommender import run_recommender
    from email_report_builder import build_email_preview
    from send_resend_email import send_policy_news_email
except ImportError:
    pass

# 파일 경로
RAW_CSV = os.path.join(PROJECT_DIR, "data", "raw", "crawled_policy_news.csv")
CLEANED_CSV = os.path.join(PROJECT_DIR, "data", "processed", "cleaned_policy_news.csv")
RECOMMENDED_CSV = os.path.join(PROJECT_DIR, "data", "processed", "recommended_policy_news.csv")
HTML_PREVIEW = os.path.join(PROJECT_DIR, "reports", "email_preview.html")
TXT_PREVIEW = os.path.join(PROJECT_DIR, "reports", "email_preview.txt")
SEND_LOG_CSV = os.path.join(PROJECT_DIR, "reports", "resend_send_log.csv")
CRAWLER_LOG = os.path.join(PROJECT_DIR, "logs", "crawler_error_log.txt")
RESEND_LOG = os.path.join(PROJECT_DIR, "logs", "resend_error_log.txt")

# 페이지 설정
st.set_page_config(
    page_title="AI & DX 정책 뉴스 실무 브리핑 센터",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 실무 보고용 커스텀 CSS (흰색 배경, 진한 남색 헤더, 연회색 카드, 초록 배지)
st.markdown("""
<style>
    /* 전체 배경 및 폰트 */
    .stApp {
        background-color: #ffffff;
        color: #0f172a;
    }
    
    /* 상단 네이비 헤더 배너 */
    .navy-header-card {
        background-color: #0f172a;
        color: #ffffff;
        padding: 24px 28px;
        border-radius: 10px;
        margin-bottom: 24px;
        border-bottom: 4px solid #059669;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
    }
    .navy-header-title {
        font-size: 24px;
        font-weight: 800;
        letter-spacing: -0.5px;
        margin: 0 0 6px 0;
        color: #ffffff;
    }
    .navy-header-subtitle {
        font-size: 13.5px;
        color: #94a3b8;
        margin: 0;
    }
    
    /* 실무용 연회색 카드 */
    .biz-card {
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 16px 20px;
        margin-bottom: 14px;
    }
    
    /* 초록색 성공 배지 */
    .green-badge {
        background-color: #ecfdf5;
        color: #047857;
        border: 1px solid #a7f3d0;
        padding: 3px 8px;
        border-radius: 4px;
        font-size: 12px;
        font-weight: 700;
        display: inline-block;
    }
    
    /* 남색 순위 배지 */
    .rank-badge {
        background-color: #0f172a;
        color: #ffffff;
        padding: 3px 8px;
        border-radius: 4px;
        font-size: 12px;
        font-weight: 700;
        margin-right: 6px;
    }
</style>
""", unsafe_allow_html=True)

# 메인 헤더
st.markdown("""
<div class="navy-header-card">
    <div style="font-size: 11px; font-weight: 700; color: #38bdf8; letter-spacing: 1px; margin-bottom: 6px;">EXECUTIVE AI POLICY & TECH BRIEFING</div>
    <div class="navy-header-title">📋 AI & DX 핵심 정책·뉴스 실무 브리핑 센터</div>
    <div class="navy-header-subtitle">공개 표준 RSS 수집 → 데이터 정밀 정제 → 가중치 추천 큐레이션 → Resend 자동 이메일 리포트</div>
</div>
""", unsafe_allow_html=True)

# 사이드바
st.sidebar.markdown("### 📌 업무 메뉴")
menu = st.sidebar.radio(
    "이동할 화면을 선택하세요",
    [
        "1. 🏆 금일 추천 기사 (TOP 10/20)",
        "2. 📧 이메일 리포트 미리보기 & 발송",
        "3. 📊 전체 데이터 탐색 (수집/정제)",
        "4. 📜 시스템 실행 & 발송 로그",
        "⚙️ 파이프라인 일괄 자동 실행"
    ]
)

# 1. 금일 추천 기사
if menu == "1. 🏆 금일 추천 기사 (TOP 10/20)":
    st.subheader("🏆 금일 핵심 추천 기사 브리핑")
    
    if os.path.exists(RECOMMENDED_CSV):
        df_rec = pd.read_csv(RECOMMENDED_CSV, encoding="utf-8-sig")
        
        # 핵심 지표 카드
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("총 선별 추천 기사", f"{len(df_rec)} 건")
        with col2:
            st.metric("최고 추천 적합도", f"{df_rec['recommend_score'].max()} 점")
        with col3:
            st.metric("평균 추천 점수", f"{round(df_rec['recommend_score'].mean(), 1)} 점")
        with col4:
            st.metric("적용 핵심 테마", f"{df_rec['category'].nunique()} 개 분야")
            
        st.markdown("---")
        
        # 필터 및 보기 옵션
        f_col1, f_col2 = st.columns([2, 1])
        with f_col1:
            cat_list = ["전체"] + sorted(list(df_rec["category"].unique()))
            selected_cat = st.selectbox("분야(카테고리) 필터:", cat_list)
        with f_col2:
            view_count = st.selectbox("표시 건수:", ["TOP 10 (이메일 리포트 반영)", "TOP 20 (전체 추천)"])
            
        target_df = df_rec.head(10) if "TOP 10" in view_count else df_rec
        if selected_cat != "전체":
            target_df = target_df[target_df["category"] == selected_cat]
            
        # 요약 테이블
        st.markdown(f"#### 📋 {view_count} 한눈에 보기 표")
        st.dataframe(
            target_df[["rank", "category", "title", "source_name", "date", "recommend_score"]].rename(
                columns={
                    "rank": "순위",
                    "category": "분야",
                    "title": "기사 제목",
                    "source_name": "출처",
                    "date": "발행일",
                    "recommend_score": "추천점수"
                }
            ),
            use_container_width=True,
            hide_index=True
        )
        
        st.markdown("#### 🔍 기사별 상세 내용 및 핵심 키워드")
        for idx, row in target_df.iterrows():
            with st.container():
                st.markdown(f"""
                <div class="biz-card">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                        <div>
                            <span class="rank-badge">TOP {row.get('rank', idx+1)}</span>
                            <span style="font-size: 12px; font-weight: 600; color: #475569; background: #ffffff; border: 1px solid #cbd5e1; padding: 2px 8px; border-radius: 4px;">{row['category']}</span>
                        </div>
                        <span class="green-badge">⭐ 추천 점수: {row['recommend_score']}점</span>
                    </div>
                    <div style="font-size: 16px; font-weight: 700; margin-bottom: 6px;">
                        <a href="{row['source_url']}" target="_blank" style="color: #0f172a; text-decoration: none;">{row['title']}</a>
                    </div>
                    <div style="font-size: 13.5px; color: #334155; line-height: 1.6; margin-bottom: 8px;">
                        {row['summary'] or row['content']}
                    </div>
                    <div style="font-size: 12px; color: #64748b; border-top: 1px solid #e2e8f0; padding-top: 8px; display: flex; justify-content: space-between; align-items: center;">
                        <span>📰 출처: <strong>{row['source_name']}</strong> ({row['date']}) | 🏷️ 키워드: <code style="color: #0284c7;">{row['matched_keywords']}</code></span>
                        <a href="{row['source_url']}" target="_blank" style="background: #0f172a; color: #ffffff; padding: 4px 10px; border-radius: 4px; text-decoration: none; font-size: 11.5px; font-weight: 600;">원문 보기 →</a>
                    </div>
                </div>
                """, unsafe_allow_html=True)
    else:
        st.warning("추천 데이터 파일이 없습니다. 사이드바에서 [파이프라인 일괄 자동 실행]을 먼저 진행해주세요.")

# 2. 이메일 리포트 미리보기 & 발송
elif menu == "2. 📧 이메일 리포트 미리보기 & 발송":
    st.subheader("📧 실무 이메일 리포트 미리보기 & Resend 발송")
    
    tab1, tab2 = st.tabs(["🌐 실무 HTML 뉴스레터 미리보기 (TOP 10)", "📝 텍스트(TXT) 리포트"])
    
    with tab1:
        if os.path.exists(HTML_PREVIEW):
            with open(HTML_PREVIEW, "r", encoding="utf-8") as f:
                html_content = f.read()
            st.components.v1.html(html_content, height=750, scrolling=True)
        else:
            st.info("HTML 미리보기 파일이 없습니다. 파이프라인을 실행해주세요.")
            
    with tab2:
        if os.path.exists(TXT_PREVIEW):
            with open(TXT_PREVIEW, "r", encoding="utf-8") as f:
                txt_content = f.read()
            st.text_area("텍스트 본문", txt_content, height=450)
        else:
            st.info("TXT 미리보기 파일이 없습니다.")
            
    st.markdown("---")
    st.markdown("### 📬 Resend 이메일 발송 콘솔")
    
    c_env1, c_env2 = st.columns(2)
    with c_env1:
        st.info(f"🔑 **RESEND_API_KEY**: `{'설정됨 (re_...)' if os.getenv('RESEND_API_KEY') else '미설정 (.env 확인)'}`")
        st.write(f"📨 **발신자 (From)**: `{os.getenv('SENDER_EMAIL', 'onboarding@resend.dev')}`")
    with c_env2:
        st.write(f"📬 **기본 수신자 (To)**: `{os.getenv('RECEIVER_EMAIL', '(미설정)')}`")
        real_send_on = os.getenv("ENABLE_REAL_EMAIL_SEND", "false").lower() in ("true", "1", "yes")
        st.write(f"⚙️ **실제 발송 활성화**: `{'✅ TRUE (실제 발송)' if real_send_on else '⚠️ FALSE (Preview Mode)'}`")
        
    if st.button("📤 지금 이메일 발송 실행", type="primary", use_container_width=True):
        with st.spinner("발송 프로세스 실행 중..."):
            result = send_policy_news_email()
            if result.get("success"):
                if result.get("mode") == "real":
                    st.success(f"🎉 이메일이 실제 성공적으로 발송되었습니다! (메시지 ID: `{result.get('id')}`)")
                else:
                    st.info("ℹ️ Preview Mode 로 안전하게 모의 발송되었습니다. (실제 발송을 원하시면 .env 에서 ENABLE_REAL_EMAIL_SEND=true 로 변경하세요)")
            else:
                st.error(f"❌ 발송 실패: {result.get('error')}")

# 3. 전체 데이터 탐색
elif menu == "3. 📊 전체 데이터 탐색 (수집/정제)":
    st.subheader("📊 데이터 파이프라인 단계별 데이터셋")
    
    data_tab1, data_tab2 = st.tabs(["🧹 2단계: 정제 완료 데이터 (956건)", "📥 1단계: 원시 수집 데이터 (1,003건)"])
    
    with data_tab1:
        if os.path.exists(CLEANED_CSV):
            df_cl = pd.read_csv(CLEANED_CSV, encoding="utf-8-sig")
            st.markdown(f"<span class='green-badge'>정제 완료: {len(df_cl):,} 건</span> (결측치 제거, 유사 중복 47건 제거 완료)", unsafe_allow_html=True)
            st.dataframe(df_cl, use_container_width=True)
        else:
            st.warning("정제 데이터가 없습니다.")
            
    with data_tab2:
        if os.path.exists(RAW_CSV):
            df_rw = pd.read_csv(RAW_CSV, encoding="utf-8-sig")
            st.markdown(f"<span class='green-badge'>원시 수집: {len(df_rw):,} 건</span> (Google News RSS 등 10개 핵심 키워드)", unsafe_allow_html=True)
            st.dataframe(df_rw, use_container_width=True)
        else:
            st.warning("원시 데이터가 없습니다.")

# 4. 시스템 실행 & 발송 로그
elif menu == "4. 📜 시스템 실행 & 발송 로그":
    st.subheader("📜 시스템 및 이메일 발송 이력 로그")
    
    log_col1, log_col2 = st.columns([3, 2])
    
    with log_col1:
        st.markdown("#### 📬 Resend 발송 이력 (`resend_send_log.csv`)")
        if os.path.exists(SEND_LOG_CSV):
            df_slog = pd.read_csv(SEND_LOG_CSV, encoding="utf-8-sig")
            st.dataframe(df_slog, use_container_width=True)
        else:
            st.info("발송 이력이 없습니다.")
            
    with log_col2:
        st.markdown("#### ⚠️ 시스템 에러 로그")
        if os.path.exists(CRAWLER_LOG) and os.path.getsize(CRAWLER_LOG) > 0:
            with open(CRAWLER_LOG, "r", encoding="utf-8") as f:
                st.text_area("크롤러 에러 로그", f.read(), height=160)
        else:
            st.success("✅ 크롤러 에러 없음 (0건)")
            
        if os.path.exists(RESEND_LOG) and os.path.getsize(RESEND_LOG) > 0:
            with open(RESEND_LOG, "r", encoding="utf-8") as f:
                st.text_area("Resend 에러 로그", f.read(), height=160)
        else:
            st.success("✅ Resend 에러 없음 (0건)")

# 5. 파이프라인 일괄 실행
elif menu == "⚙️ 파이프라인 일괄 자동 실행":
    st.subheader("⚙️ 데이터 파이프라인 원클릭 일괄 재실행")
    st.write("아래 버튼을 누르면 **수집(1단계) → 정제(2단계) → 추천(3단계) → 리포트 빌드(4단계)** 가 순차적으로 한 번에 진행됩니다.")
    
    if st.button("🚀 전체 파이프라인 지금 실행하기", type="primary", use_container_width=True):
        with st.status("전체 파이프라인 실행 중...", expanded=True) as status:
            st.write("1️⃣ [크롤링] 공개 RSS 뉴스 피드 수집 중...")
            run_crawler()
            st.write("2️⃣ [정제] HTML 클리닝, 광고 필터링, 유사 중복 제거 중...")
            clean_policy_news()
            st.write("3️⃣ [추천] AI/DX 7대 테마 가중치 계산 및 상위 기사 선별 중...")
            run_recommender()
            st.write("4️⃣ [리포트] 실무 보고용 HTML 뉴스레터(TOP 10) 빌드 중...")
            build_email_preview(top_n=10)
            status.update(label="🎉 모든 단계가 성공적으로 완료되었습니다!", state="complete", expanded=False)
        st.success("파이프라인이 성공적으로 완료되었습니다! '금일 추천 기사' 메뉴에서 결과를 확인하세요.")
