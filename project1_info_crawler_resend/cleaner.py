"""
수집된 정책/뉴스 데이터 정제 모듈 (cleaner.py)
- 원시 데이터(crawled_policy_news.csv)를 읽어 정제 작업을 수행합니다.
- HTML 태그, 광고성 문구, 너무 짧은 본문, 빈 제목, 중복/유사 기사를 제거합니다.
- 결과는 data/processed/cleaned_policy_news.csv 에 저장됩니다.
"""

import os
import re
import html
import pandas as pd
from bs4 import BeautifulSoup

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_CSV_PATH = os.path.join(BASE_DIR, "data", "raw", "crawled_policy_news.csv")
PROCESSED_DIR = os.path.join(BASE_DIR, "data", "processed")
CLEANED_CSV_PATH = os.path.join(PROCESSED_DIR, "cleaned_policy_news.csv")

os.makedirs(PROCESSED_DIR, exist_ok=True)

# 광고 및 상투적 문구 패턴
AD_PATTERNS = [
    r"\[?저작권자\s*©[^\]]+무단전재\s*및\s*재배포\s*금지\]?",
    r"무단전재\s*및\s*재배포\s*금지",
    r"All\s+rights\s+reserved\.?",
    r"Copyrights?\s*©?[^.]+reserved\.?",
    r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+",  # 이메일 주소
    r"▶\s*.*",
    r"◆\s*.*",
    r"\[사진=[^\]]+\]",
    r"\[그래픽=[^\]]+\]",
    r"기자\s*=\s*",
    r"\[이데일리[^\]]*\]",
    r"\[연합뉴스[^\]]*\]",
    r"\[뉴시스[^\]]*\]",
    r"\[전자신문[^\]]*\]",
    r"\[지디넷코리아[^\]]*\]",
    r"\[디지털타임스[^\]]*\]",
    r"구독하기",
    r"네이버에서\s*구독하세요"
]


def clean_text(text: str) -> str:
    """텍스트에서 HTML 잔여물, 특수문자, 광고 문구를 정리합니다."""
    if not isinstance(text, str) or not text.strip():
        return ""
    
    # HTML unescape & 파싱
    text = html.unescape(text)
    soup = BeautifulSoup(text, "html.parser")
    text = soup.get_text(separator=" ", strip=True)
    
    # 광고 문구 제거
    for pat in AD_PATTERNS:
        text = re.sub(pat, " ", text, flags=re.IGNORECASE)
        
    # 특수문자 및 연속 공백 정리
    text = re.sub(r"[\r\n\t]+", " ", text)
    text = re.sub(r"\s{2,}", " ", text)
    return text.strip()


def normalize_title_for_dedup(title: str) -> str:
    """유사 중복 검출을 위해 특수문자 및 공백을 제거한 표준화 문자열을 만듭니다."""
    if not title:
        return ""
    # 특수문자, 언론사 태그 등 제거
    cleaned = re.sub(r"\[[^\]]*\]|\([^\)]*\)", "", title)
    cleaned = re.sub(r"[^가-힣a-zA-Z0-9]", "", cleaned)
    return cleaned.lower()


def clean_policy_news(raw_csv_path: str = RAW_CSV_PATH, output_csv_path: str = CLEANED_CSV_PATH) -> pd.DataFrame:
    print("=" * 60)
    print("🧹 [2단계: 데이터 정제] cleaner.py 실행")
    print("=" * 60)
    
    if not os.path.exists(raw_csv_path):
        raise FileNotFoundError(f"원시 데이터 파일을 찾을 수 없습니다: {raw_csv_path}")
        
    df = pd.read_csv(raw_csv_path, encoding="utf-8-sig")
    initial_count = len(df)
    print(f"[*] 원시 데이터 로드: {initial_count} 건")
    
    # 1. 결측 제목 및 결측치 필터링
    df["title"] = df["title"].fillna("").astype(str).str.strip()
    df["content"] = df["content"].fillna("").astype(str).str.strip()
    df["summary"] = df["summary"].fillna("").astype(str).str.strip()
    
    before_null_filter = len(df)
    df = df[df["title"] != ""].copy()
    null_title_removed = before_null_filter - len(df)
    
    # 2. 텍스트 정제 (HTML 태그, 광고 문구 등)
    df["title"] = df["title"].apply(clean_text)
    df["content"] = df["content"].apply(clean_text)
    df["summary"] = df["summary"].apply(clean_text)
    
    # 3. 너무 짧은 본문 필터링 (15자 미만)
    before_len_filter = len(df)
    df = df[df["content"].str.len() >= 15].copy()
    short_content_removed = before_len_filter - len(df)
    
    # 4. 중복 및 유사 기사 제거
    before_dedup = len(df)
    # 1차: URL 기준 중복 제거
    df = df.drop_duplicates(subset=["source_url"]).copy()
    # 2차: 정규화된 제목 기준 유사 중복 제거
    df["norm_title"] = df["title"].apply(normalize_title_for_dedup)
    df = df[df["norm_title"] != ""].copy()
    df = df.drop_duplicates(subset=["norm_title"]).copy()
    df = df.drop(columns=["norm_title"])
    
    duplicate_removed = before_dedup - len(df)
    total_null_removed = null_title_removed + short_content_removed
    
    # 5. article_id 재부여 및 정렬
    df = df.reset_index(drop=True)
    df["article_id"] = [f"CLEAN_{i+1:04d}" for i in range(len(df))]
    
    # CSV 저장
    df.to_csv(output_csv_path, index=False, encoding="utf-8-sig")
    
    print(f"\n[정제 결과 통계]")
    print(f" - 원본 데이터 수: {initial_count} 건")
    print(f" - 결측치 및 유효하지 않은 데이터 제거: {total_null_removed} 건 (빈제목 {null_title_removed}건, 짧은본문 {short_content_removed}건)")
    print(f" - 중복 및 유사 기사 제거: {duplicate_removed} 건")
    print(f" - 최종 정제 완료 데이터 수: {len(df)} 건")
    print(f"💾 정제 파일 저장 완료: {output_csv_path}")
    print("=" * 60)
    
    return df


if __name__ == "__main__":
    clean_policy_news()
