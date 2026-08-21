"""
정책 및 뉴스 추천 알고리즘 모듈 (recommender.py)
- 정제된 데이터(cleaned_policy_news.csv)를 읽어 AI, 자동화, 클라우드, 데이터, 보안, 디지털 전환 기준 추천 점수를 산출합니다.
- 상위 20개 추천 기사를 data/processed/recommended_policy_news.csv 에 저장합니다.
"""

import os
import re
from datetime import datetime
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROCESSED_DIR = os.path.join(BASE_DIR, "data", "processed")
CLEANED_CSV_PATH = os.path.join(PROCESSED_DIR, "cleaned_policy_news.csv")
RECOMMENDED_CSV_PATH = os.path.join(PROCESSED_DIR, "recommended_policy_news.csv")

# 7대 핵심 테마 키워드 정의
KEYWORD_CATEGORIES = {
    "생성형 AI": ["생성형 ai", "생성형 인공지능", "generative ai", "llm", "sllm", "chatgpt", "챗gpt", "gpt", "오픈ai", "클로드", "딥마인드", "거대언어모델"],
    "AI": ["ai", "인공지능", "머신러닝", "딥러닝", "인공 지능", "ai 생태계", "ai 에이전트", "인공신경망"],
    "자동화": ["자동화", "rpa", "업무 자동화", "무인화", "스마트 팩토리", "프로세스 자동화", "에이전틱"],
    "클라우드": ["클라우드", "cloud", "saas", "paas", "iaas", "msp", "하이브리드 클라우드", "클라우드 네이티브", "클라우드 컴퓨팅"],
    "데이터": ["데이터", "빅데이터", "데이터 분석", "data", "데이터 안심구역", "데이터 레이크", "거버넌스", "데이터 플랫폼"],
    "보안": ["보안", "정보보안", "사이버보안", "해킹", "랜섬웨어", "제로트러스트", "security", "개인정보", "보안관제", "취약점"],
    "디지털 전환": ["디지털 전환", "dx", "ax", "디지털혁신", "디지털 플랫폼 정부", "디지털플랫폼정부", "디지털 정부", "스마트 정부", "전자정부"]
}


def calculate_recommendation_score(row: pd.Series) -> tuple[float, list[str], str]:
    """기사의 제목, 본문, 날짜를 바탕으로 추천 점수와 매칭 키워드, 주요 카테고리를 계산합니다."""
    title = str(row.get("title", "")).lower()
    content = str(row.get("content", "")).lower()
    summary = str(row.get("summary", "")).lower()
    combined_body = f"{content} {summary}"
    
    score = 0.0
    matched_categories = []
    matched_keywords = []
    
    # 1. 키워드 및 카테고리 매칭 점수
    for category, kw_list in KEYWORD_CATEGORIES.items():
        cat_matched = False
        cat_score = 0.0
        
        for kw in kw_list:
            # 단어 경계 또는 단순 매칭
            kw_lower = kw.lower()
            in_title = kw_lower in title
            in_body = kw_lower in combined_body
            
            if in_title:
                cat_score += 4.0  # 제목에 포함 시 가중치 4점
                matched_keywords.append(kw)
                cat_matched = True
            elif in_body:
                cat_score += 1.5  # 본문에 포함 시 가중치 1.5점
                matched_keywords.append(kw)
                cat_matched = True
                
        if cat_matched:
            # 한 카테고리당 최대 10점까지 인정
            score += min(cat_score, 10.0)
            matched_categories.append(category)
            
    # 2. 카테고리 융합 보너스 (여러 기술 분야를 아우를수록 가산점)
    if len(matched_categories) >= 2:
        score += (len(matched_categories) - 1) * 2.0
        
    # 3. 최신성 가산점
    pub_date_str = str(row.get("date", ""))
    try:
        pub_dt = datetime.strptime(pub_date_str[:10], "%Y-%m-%d")
        now_dt = datetime.now()
        days_diff = (now_dt - pub_dt).days
        if days_diff <= 1:
            score += 2.0
        elif days_diff <= 3:
            score += 1.0
    except Exception:
        pass
        
    # 주요 카테고리 결정
    primary_category = matched_categories[0] if matched_categories else "일반/IT"
    
    return round(score, 1), list(set(matched_keywords)), primary_category


def run_recommender(cleaned_csv_path: str = CLEANED_CSV_PATH, output_csv_path: str = RECOMMENDED_CSV_PATH, top_n: int = 20) -> pd.DataFrame:
    print("=" * 60)
    print("⭐ [3단계: 기사 추천] recommender.py 실행")
    print("=" * 60)
    
    if not os.path.exists(cleaned_csv_path):
        raise FileNotFoundError(f"정제 데이터 파일을 찾을 수 없습니다: {cleaned_csv_path}")
        
    df = pd.read_csv(cleaned_csv_path, encoding="utf-8-sig")
    print(f"[*] 정제 데이터 로드: {len(df)} 건")
    
    # 추천 점수, 매칭 키워드, 주요 카테고리 계산
    scores = []
    matched_kws = []
    categories = []
    
    for _, row in df.iterrows():
        s, kws, cat = calculate_recommendation_score(row)
        scores.append(s)
        matched_kws.append(", ".join(kws[:5]))  # 상위 5개 표시
        categories.append(cat)
        
    df["recommend_score"] = scores
    df["matched_keywords"] = matched_kws
    df["category"] = categories
    
    # 점수 기준 내림차순 정렬 (동점일 경우 최신 날짜 우선)
    df_sorted = df.sort_values(by=["recommend_score", "date"], ascending=[False, False]).reset_index(drop=True)
    
    # 상위 N건 (Top 20) 추출
    top_df = df_sorted.head(top_n).copy()
    top_df["rank"] = range(1, len(top_df) + 1)
    
    # 상위 20건 CSV 저장
    top_df.to_csv(output_csv_path, index=False, encoding="utf-8-sig")
    print(f"💾 추천 상위 {top_n}건 저장 완료: {output_csv_path}")
    
    # [Evaluate] 상위 5건 출력
    print("\n" + "=" * 60)
    print("🏆 [추천 점수 상위 5건 결과]")
    print("=" * 60)
    for idx, row in top_df.head(5).iterrows():
        print(f"[{row['rank']}위] 점수: {row['recommend_score']}점 | 카테고리: {row['category']}")
        print(f"     제목: {row['title']}")
        print(f"     출처: {row['source_name']} ({row['date']}) | 키워드: {row['matched_keywords']}")
        print("-" * 60)
        
    return top_df


if __name__ == "__main__":
    run_recommender()
