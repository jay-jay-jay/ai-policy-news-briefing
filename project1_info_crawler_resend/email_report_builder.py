"""
이메일 리포트 빌더 모듈 (email_report_builder.py)
- data/processed/recommended_policy_news.csv 를 읽어 실무 보고용 스타일의 이메일 리포트를 생성합니다.
- 색상 테마: 흰색 배경(#ffffff), 진한 남색 헤더(#0f172a / #1e293b), 연한 회색 카드(#f8fafc), 초록색 성공 상태 배지(#ecfdf5 / #059669)
- 추천 기사 TOP 10 을 보기 쉬운 카드형 및 요약 표 형태로 배치합니다.
- reports/email_preview.html 및 reports/email_preview.txt 를 생성합니다.
"""

import os
import html
from datetime import datetime
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROCESSED_DIR = os.path.join(BASE_DIR, "data", "processed")
RECOMMENDED_CSV_PATH = os.path.join(PROCESSED_DIR, "recommended_policy_news.csv")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")

os.makedirs(REPORTS_DIR, exist_ok=True)

HTML_PREVIEW_PATH = os.path.join(REPORTS_DIR, "email_preview.html")
TXT_PREVIEW_PATH = os.path.join(REPORTS_DIR, "email_preview.txt")


def generate_html_report(df: pd.DataFrame, report_date: str = None, top_n: int = 10) -> str:
    """실무 보고서 스타일의 반응형 HTML 뉴스레터를 생성합니다 (TOP 10 기준)."""
    if report_date is None:
        now = datetime.now()
        report_date = f"{now.year}년 {now.month:02d}월 {now.day:02d}일"
        
    # 상위 TOP N 건 추출
    top_df = df.head(top_n).copy() if not df.empty else df
    total_articles = len(top_df)
    avg_score = round(top_df["recommend_score"].mean(), 1) if not top_df.empty else 0
    top_score = top_df["recommend_score"].max() if not top_df.empty else 0
    
    # 카테고리 통계
    cat_counts = top_df["category"].value_counts().to_dict() if not top_df.empty else {}
    cat_badges_html = " ".join([
        f'<span style="background-color: #f1f5f9; color: #0f172a; border: 1px solid #cbd5e1; padding: 4px 10px; border-radius: 6px; font-size: 12px; font-weight: 600; margin-right: 6px; display: inline-block; margin-bottom: 4px;">{k} <strong>{v}건</strong></span>'
        for k, v in cat_counts.items()
    ])

    # 1. TOP 10 요약 브리핑 테이블 (표형)
    summary_table_rows = ""
    for idx, row in top_df.iterrows():
        rank = row.get("rank", idx + 1)
        title = html.escape(str(row.get("title", "")))
        source_url = row.get("source_url", "#")
        source_name = html.escape(str(row.get("source_name", "출처 미상")))
        score = row.get("recommend_score", 0.0)
        category = html.escape(str(row.get("category", "IT/정책")))
        
        row_bg = "#ffffff" if idx % 2 == 0 else "#f8fafc"
        
        summary_table_rows += f"""
        <tr style="background-color: {row_bg}; border-bottom: 1px solid #e2e8f0;">
            <td style="padding: 10px 12px; text-align: center; font-weight: 700; color: #0f172a; font-size: 13px;">TOP {rank}</td>
            <td style="padding: 10px 12px; font-size: 12px; color: #475569; font-weight: 600;">{category}</td>
            <td style="padding: 10px 12px; font-size: 13px;">
                <a href="{source_url}" target="_blank" style="color: #0f172a; text-decoration: none; font-weight: 600;">{title}</a>
            </td>
            <td style="padding: 10px 12px; font-size: 12px; color: #64748b; white-space: nowrap;">{source_name}</td>
            <td style="padding: 10px 12px; text-align: center; font-size: 12px; font-weight: 700; color: #059669; white-space: nowrap;">
                <span style="background-color: #ecfdf5; border: 1px solid #a7f3d0; padding: 2px 6px; border-radius: 4px;">{score}점</span>
            </td>
        </tr>
        """

    # 2. 개별 기사 카드 (카드형)
    article_cards_html = ""
    for idx, row in top_df.iterrows():
        rank = row.get("rank", idx + 1)
        title = html.escape(str(row.get("title", "")))
        summary = html.escape(str(row.get("summary", "") or row.get("content", "")))
        source_url = row.get("source_url", "#")
        source_name = html.escape(str(row.get("source_name", "출처 미상")))
        pub_date = str(row.get("date", ""))
        score = row.get("recommend_score", 0.0)
        category = html.escape(str(row.get("category", "IT/정책")))
        matched_kws = str(row.get("matched_keywords", ""))
        
        # 키워드 배지
        kw_badges = ""
        if matched_kws:
            kw_list = [k.strip() for k in matched_kws.split(",") if k.strip()]
            kw_badges = " ".join([
                f'<span style="background-color: #ffffff; border: 1px solid #cbd5e1; color: #334155; padding: 2px 8px; border-radius: 4px; font-size: 11px; margin-right: 4px;">#{html.escape(k)}</span>'
                for k in kw_list[:4]
            ])
            
        rank_badge_bg = "#0f172a" if rank <= 3 else "#334155"
        
        article_cards_html += f"""
        <div style="background-color: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 18px 20px; margin-bottom: 16px; box-shadow: 0 1px 3px rgba(0,0,0,0.03);">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; flex-wrap: wrap; gap: 8px;">
                <div>
                    <span style="background-color: {rank_badge_bg}; color: #ffffff; padding: 4px 10px; border-radius: 4px; font-size: 12px; font-weight: 700; margin-right: 8px;">TOP {rank}</span>
                    <span style="background-color: #ffffff; border: 1px solid #94a3b8; color: #0f172a; padding: 3px 8px; border-radius: 4px; font-size: 12px; font-weight: 600;">{category}</span>
                </div>
                <div style="font-size: 13px; font-weight: 700; color: #059669; background-color: #ecfdf5; border: 1px solid #10b981; padding: 3px 10px; border-radius: 6px;">
                    ⭐ 추천 점수: {score}점
                </div>
            </div>
            
            <h3 style="margin: 0 0 10px 0; font-size: 16px; line-height: 1.45; font-weight: 700;">
                <a href="{source_url}" target="_blank" style="color: #0f172a; text-decoration: none;">{title}</a>
            </h3>
            
            <p style="margin: 0 0 12px 0; color: #334155; font-size: 13.5px; line-height: 1.6;">
                {summary}
            </p>
            
            <div style="border-top: 1px solid #e2e8f0; padding-top: 10px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;">
                <div style="font-size: 12px; color: #64748b;">
                    <span>📰 <strong>{source_name}</strong></span> | <span>📅 {pub_date}</span>
                    <div style="margin-top: 5px;">{kw_badges}</div>
                </div>
                <div>
                    <a href="{source_url}" target="_blank" style="display: inline-block; background-color: #0f172a; color: #ffffff; text-decoration: none; padding: 6px 14px; border-radius: 5px; font-size: 12px; font-weight: 600;">원문 기사 보기 →</a>
                </div>
            </div>
        </div>
        """

    html_template = f"""<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI & DX 핵심 기술·정책 실무 브리핑</title>
</head>
<body style="margin: 0; padding: 20px 0; background-color: #f1f5f9; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Noto Sans KR', Helvetica, Arial, sans-serif; color: #0f172a;">
    <div style="max-width: 760px; margin: 0 auto; background-color: #ffffff; border-radius: 12px; overflow: hidden; border: 1px solid #cbd5e1; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);">
        
        <!-- 1. 진한 남색 헤더 영역 -->
        <div style="background-color: #0f172a; padding: 32px 30px; color: #ffffff; border-bottom: 3px solid #059669;">
            <div style="display: inline-block; background-color: rgba(255, 255, 255, 0.12); padding: 4px 10px; border-radius: 4px; font-size: 11.5px; font-weight: 600; letter-spacing: 0.5px; margin-bottom: 10px; color: #94a3b8;">
                AI & DIGITAL POLICY DAILY REPORT
            </div>
            <h1 style="margin: 0 0 8px 0; font-size: 24px; font-weight: 800; letter-spacing: -0.5px;">
                🚀 AI & DX 핵심 정책·기술 브리핑 (TOP {total_articles})
            </h1>
            <p style="margin: 0; font-size: 13.5px; color: #94a3b8;">
                발행일자: <strong>{report_date}</strong> | 수집 소스: Google News RSS & 전문 언론사 피드
            </p>
        </div>

        <!-- 2. 본문 컨테이너 -->
        <div style="padding: 26px 30px; background-color: #ffffff;">
            
            <!-- 실무 요약 통계 박스 -->
            <div style="background-color: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 18px; margin-bottom: 24px;">
                <h4 style="margin: 0 0 12px 0; font-size: 13px; color: #475569; text-transform: uppercase; font-weight: 700; letter-spacing: 0.5px;">
                    📊 금일 브리핑 요약 지표
                </h4>
                <div style="display: flex; gap: 12px; margin-bottom: 12px; flex-wrap: wrap;">
                    <div style="flex: 1; min-width: 130px; background-color: #ffffff; padding: 12px 14px; border-radius: 6px; border: 1px solid #cbd5e1;">
                        <div style="font-size: 11.5px; color: #64748b;">선별 추천 기사</div>
                        <div style="font-size: 20px; font-weight: 800; color: #0f172a;">{total_articles} 건</div>
                    </div>
                    <div style="flex: 1; min-width: 130px; background-color: #ffffff; padding: 12px 14px; border-radius: 6px; border: 1px solid #cbd5e1;">
                        <div style="font-size: 11.5px; color: #64748b;">최고 추천 점수</div>
                        <div style="font-size: 20px; font-weight: 800; color: #059669;">{top_score} 점</div>
                    </div>
                    <div style="flex: 1; min-width: 130px; background-color: #ffffff; padding: 12px 14px; border-radius: 6px; border: 1px solid #cbd5e1;">
                        <div style="font-size: 11.5px; color: #64748b;">평균 추천 점수</div>
                        <div style="font-size: 20px; font-weight: 800; color: #0284c7;">{avg_score} 점</div>
                    </div>
                </div>
                <div style="font-size: 12px; color: #64748b; margin-top: 6px;">
                    <span style="font-weight: 600; margin-right: 6px;">분야별 기사 수:</span> {cat_badges_html}
                </div>
            </div>

            <!-- 표형 요약 목록 -->
            <div style="margin-bottom: 28px;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                    <h2 style="margin: 0; font-size: 16px; font-weight: 700; color: #0f172a;">
                        📋 TOP {total_articles} 기사 한눈에 보기
                    </h2>
                    <span style="background-color: #ecfdf5; color: #047857; border: 1px solid #a7f3d0; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600;">
                        ✓ AI 적합도 순 정렬
                    </span>
                </div>
                <table style="width: 100%; border-collapse: collapse; border: 1px solid #e2e8f0; border-radius: 8px; overflow: hidden;">
                    <thead>
                        <tr style="background-color: #0f172a; color: #ffffff;">
                            <th style="padding: 10px 12px; font-size: 12px; width: 60px; text-align: center;">순위</th>
                            <th style="padding: 10px 12px; font-size: 12px; width: 90px; text-align: left;">카테고리</th>
                            <th style="padding: 10px 12px; font-size: 12px; text-align: left;">기사 제목</th>
                            <th style="padding: 10px 12px; font-size: 12px; width: 90px; text-align: left;">출처</th>
                            <th style="padding: 10px 12px; font-size: 12px; width: 70px; text-align: center;">점수</th>
                        </tr>
                    </thead>
                    <tbody>
                        {summary_table_rows}
                    </tbody>
                </table>
            </div>

            <!-- 개별 기사 상세 카드 목록 -->
            <div style="margin-bottom: 15px;">
                <h2 style="margin: 0 0 14px 0; font-size: 16px; font-weight: 700; color: #0f172a;">
                    🔍 상세 요약 및 키워드 분석 (TOP {total_articles})
                </h2>
                {article_cards_html}
            </div>

        </div>

        <!-- 3. 깔끔한 연회색 푸터 영역 -->
        <div style="background-color: #f8fafc; border-top: 1px solid #e2e8f0; padding: 22px 30px; text-align: center; font-size: 12px; color: #64748b;">
            <p style="margin: 0 0 4px 0; font-weight: 600; color: #475569;">AI & DX 정책 뉴스 큐레이션 브리핑 시스템</p>
            <p style="margin: 0; color: #94a3b8;">본 메일은 공개 RSS 피드를 기반으로 자동 수집 및 정제된 실무 보고용 리포트입니다.</p>
        </div>

    </div>
</body>
</html>
"""
    return html_template


def generate_text_report(df: pd.DataFrame, report_date: str = None, top_n: int = 10) -> str:
    """텍스트 기반 이메일 본문을 생성합니다 (TOP 10 기준)."""
    if report_date is None:
        now = datetime.now()
        report_date = f"{now.year}-{now.month:02d}-{now.day:02d}"
        
    top_df = df.head(top_n).copy() if not df.empty else df
    
    lines = []
    lines.append("=" * 70)
    lines.append(f"  🚀 AI & DX 핵심 정책·기술 실무 브리핑 (TOP {len(top_df)}) - {report_date}")
    lines.append("=" * 70)
    lines.append(f"총 선별 기사: {len(top_df)}건 | 최고 점수: {top_df['recommend_score'].max() if not top_df.empty else 0}점")
    lines.append("=" * 70)
    lines.append("")
    
    for idx, row in top_df.iterrows():
        rank = row.get("rank", idx + 1)
        title = row.get("title", "")
        summary = row.get("summary", "") or row.get("content", "")
        source_url = row.get("source_url", "")
        source_name = row.get("source_name", "출처 미상")
        pub_date = row.get("date", "")
        score = row.get("recommend_score", 0.0)
        category = row.get("category", "IT/정책")
        matched_kws = row.get("matched_keywords", "")
        
        lines.append(f"[{rank}위] [{category}] {title}")
        lines.append(f" ⭐ 추천 점수: {score}점 | 출처: {source_name} ({pub_date})")
        if matched_kws:
            lines.append(f" 🏷️ 키워드: {matched_kws}")
        lines.append(f" 📝 요약: {summary}")
        lines.append(f" 🔗 링크: {source_url}")
        lines.append("-" * 70)
        lines.append("")
        
    lines.append("본 리포트는 자동 수집 및 정제 시스템에 의해 생성되었습니다.")
    lines.append("=" * 70)
    
    return "\n".join(lines)


def build_email_preview(recommended_csv_path: str = RECOMMENDED_CSV_PATH, html_out: str = HTML_PREVIEW_PATH, txt_out: str = TXT_PREVIEW_PATH, top_n: int = 10):
    print("=" * 65)
    print(f"📧 [4단계: 이메일 리포트 빌더] 실무 보고용 TOP {top_n} 리포트 생성")
    print("=" * 65)
    
    if not os.path.exists(recommended_csv_path):
        raise FileNotFoundError(f"추천 데이터 파일을 찾을 수 없습니다: {recommended_csv_path}")
        
    df = pd.read_csv(recommended_csv_path, encoding="utf-8-sig")
    print(f"[*] 추천 데이터 로드: {len(df)} 건 (상위 {top_n}건 리포트 반영)")
    
    # HTML 생성 및 저장
    html_content = generate_html_report(df, top_n=top_n)
    with open(html_out, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"📄 HTML 실무 리포트 저장 완료: {html_out}")
    
    # TXT 생성 및 저장
    txt_content = generate_text_report(df, top_n=top_n)
    with open(txt_out, "w", encoding="utf-8") as f:
        f.write(txt_content)
    print(f"📄 TXT 실무 리포트 저장 완료: {txt_out}")
    
    print("\n[리포트 빌드 성공]")
    print(f" - 반영 기사 수: TOP {min(len(df), top_n)} 건")
    print("=" * 65)
    
    return html_content, txt_content


if __name__ == "__main__":
    build_email_preview(top_n=10)
