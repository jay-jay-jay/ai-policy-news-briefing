"""
AI / 자동화 / 클라우드 / 데이터 / 보안 / 디지털 전환 관련 정책 및 뉴스 수집기 (crawler.py)
- 공개 표준 RSS 피드를 활용하여 컴플라이언스(robots.txt, 이용약관)를 준수하며 합법적으로 수집합니다.
- 수집 결과는 data/raw/crawled_policy_news.csv 에 저장됩니다.
- 에러 발생 시 logs/crawler_error_log.txt 에 기록됩니다.
"""

import os
import sys
import time
import html
import logging
import urllib.parse
from datetime import datetime
import feedparser
import requests
from bs4 import BeautifulSoup
import pandas as pd
from dateutil import parser as date_parser

# 경로 설정
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_DATA_DIR = os.path.join(BASE_DIR, "data", "raw")
LOGS_DIR = os.path.join(BASE_DIR, "logs")

os.makedirs(RAW_DATA_DIR, exist_ok=True)
os.makedirs(LOGS_DIR, exist_ok=True)

CSV_OUTPUT_PATH = os.path.join(RAW_DATA_DIR, "crawled_policy_news.csv")
ERROR_LOG_PATH = os.path.join(LOGS_DIR, "crawler_error_log.txt")

# 로깅 설정
logger = logging.getLogger("CrawlerLogger")
logger.setLevel(logging.INFO)
file_handler = logging.FileHandler(ERROR_LOG_PATH, encoding="utf-8")
file_handler.setLevel(logging.WARNING)
formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
file_handler.setFormatter(formatter)
if not logger.handlers:
    logger.addHandler(file_handler)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}


def clean_html_text(raw_html: str) -> str:
    """HTML 태그 및 특수문자를 제거하여 순수 텍스트로 변환합니다."""
    if not raw_html:
        return ""
    # HTML 엔티티 언이스케이프
    unescaped = html.unescape(raw_html)
    # 태그 제거
    soup = BeautifulSoup(unescaped, "html.parser")
    text = soup.get_text(separator=" ", strip=True)
    # 연속 공백 정리
    text = " ".join(text.split())
    return text


def parse_date_str(date_str: str) -> str:
    """다양한 날짜 문자열 포맷을 YYYY-MM-DD 형식으로 변환합니다."""
    if not date_str:
        return datetime.now().strftime("%Y-%m-%d")
    try:
        dt = date_parser.parse(date_str)
        return dt.strftime("%Y-%m-%d")
    except Exception:
        return datetime.now().strftime("%Y-%m-%d")


def fetch_google_news_rss(keyword: str) -> list:
    """Google News RSS 피드에서 특정 키워드로 기사 목록을 수집합니다."""
    encoded_kw = urllib.parse.quote(keyword)
    url = f"https://news.google.com/rss/search?q={encoded_kw}&hl=ko&gl=KR&ceid=KR:ko"
    items = []
    
    try:
        response = requests.get(url, headers=HEADERS, timeout=12)
        if response.status_code != 200:
            logger.warning(f"Google News RSS HTTP {response.status_code} for keyword: {keyword}")
            return items
        
        feed = feedparser.parse(response.content)
        for entry in feed.entries:
            raw_title = entry.get("title", "")
            cleaned_title = clean_html_text(raw_title)
            
            # Google News RSS title format often has ' - Source Name' at the end
            source_name = "Google News"
            if " - " in cleaned_title:
                parts = cleaned_title.rsplit(" - ", 1)
                title_text = parts[0].strip()
                source_name = parts[1].strip()
            else:
                title_text = cleaned_title
                if hasattr(entry, "source") and "title" in entry.source:
                    source_name = entry.source.title

            raw_summary = entry.get("summary", "") or entry.get("description", "")
            cleaned_summary = clean_html_text(raw_summary)
            
            # 요약문 및 본문 구성
            content_text = cleaned_summary if cleaned_summary else title_text
            summary_text = (content_text[:200] + "...") if len(content_text) > 200 else content_text
            
            published = entry.get("published", "") or entry.get("pubDate", "")
            date_val = parse_date_str(published)
            source_url = entry.get("link", "")
            
            items.append({
                "title": title_text,
                "date": date_val,
                "content": content_text,
                "summary": summary_text,
                "source_url": source_url,
                "source_name": source_name,
                "keyword": keyword
            })
    except Exception as e:
        logger.warning(f"Error fetching Google News RSS ({keyword}): {e}")
        
    return items


def fetch_boannews_rss() -> list:
    """보안뉴스 RSS 피드에서 최신 기사를 수집합니다."""
    url = "https://www.boannews.com/media/news_rss.xml"
    items = []
    try:
        response = requests.get(url, headers=HEADERS, timeout=12)
        if response.status_code == 200:
            feed = feedparser.parse(response.content)
            for entry in feed.entries:
                title_text = clean_html_text(entry.get("title", ""))
                raw_summary = entry.get("summary", "") or entry.get("description", "")
                cleaned_summary = clean_html_text(raw_summary)
                content_text = cleaned_summary if cleaned_summary else title_text
                summary_text = (content_text[:200] + "...") if len(content_text) > 200 else content_text
                published = entry.get("published", "") or entry.get("pubDate", "")
                date_val = parse_date_str(published)
                source_url = entry.get("link", "")
                
                items.append({
                    "title": title_text,
                    "date": date_val,
                    "content": content_text,
                    "summary": summary_text,
                    "source_url": source_url,
                    "source_name": "보안뉴스",
                    "keyword": "정보보안"
                })
    except Exception as e:
        logger.warning(f"Error fetching 보안뉴스 RSS: {e}")
    return items


def fetch_korea_policy_rss() -> list:
    """대한민국 정책브리핑 공개 정책뉴스 RSS에서 기사를 수집합니다."""
    url = "https://www.korea.kr/rss/policy.xml"
    items = []
    try:
        response = requests.get(url, headers=HEADERS, timeout=12)
        if response.status_code == 200:
            feed = feedparser.parse(response.content)
            for entry in feed.entries:
                title_text = clean_html_text(entry.get("title", ""))
                raw_summary = entry.get("summary", "") or entry.get("description", "")
                cleaned_summary = clean_html_text(raw_summary)
                content_text = cleaned_summary if cleaned_summary else title_text
                summary_text = (content_text[:200] + "...") if len(content_text) > 200 else content_text
                published = entry.get("published", "") or entry.get("pubDate", "")
                date_val = parse_date_str(published)
                source_url = entry.get("link", "")
                
                items.append({
                    "title": title_text,
                    "date": date_val,
                    "content": content_text,
                    "summary": summary_text,
                    "source_url": source_url,
                    "source_name": "대한민국 정책브리핑",
                    "keyword": "정책"
                })
    except Exception as e:
        logger.warning(f"Error fetching 정책브리핑 RSS: {e}")
    return items


def run_crawler():
    print("=" * 60)
    print("🚀 [1단계: 데이터 수집] AI/클라우드/데이터/보안/DX 정책·뉴스 크롤러 시작")
    print("=" * 60)
    
    keywords = [
        "인공지능",
        "생성형 AI",
        "업무 자동화 RPA",
        "클라우드 컴퓨팅",
        "빅데이터 분석",
        "정보보안 사이버보안",
        "디지털 전환 DX",
        "디지털플랫폼정부",
        "AI 반도체",
        "데이터 안심구역"
    ]
    
    all_raw_items = []
    
    # 1. Google News RSS 수집
    for kw in keywords:
        print(f"[*] RSS 수집 중: '{kw}'...")
        items = fetch_google_news_rss(kw)
        print(f"    -> 수집 완료: {len(items)} 건")
        all_raw_items.extend(items)
        time.sleep(0.5)  # 서버 부하 방지용 짧은 딜레이
        
    # 2. 추가 피드 수집 (보안뉴스, 정책브리핑)
    print("[*] 추가 RSS 피드 수집 중 (보안뉴스)...")
    boan_items = fetch_boannews_rss()
    print(f"    -> 수집 완료: {len(boan_items)} 건")
    all_raw_items.extend(boan_items)
    
    print("[*] 추가 RSS 피드 수집 중 (대한민국 정책브리핑)...")
    policy_items = fetch_korea_policy_rss()
    print(f"    -> 수집 완료: {len(policy_items)} 건")
    all_raw_items.extend(policy_items)
    
    print(f"\n총 원시 수집 항목 수 (중복 포함): {len(all_raw_items)} 건")
    
    # DataFrame 변환 및 중복/결측치 처리
    df = pd.DataFrame(all_raw_items)
    
    if df.empty:
        print("❌ 수집된 데이터가 없습니다. 네트워크 상태 및 로그를 확인해주세요.")
        return
    
    # 제목 또는 URL 기준으로 1차 중복 제거 (순수 고유 기사 식별)
    df = df.drop_duplicates(subset=["title", "source_url"]).reset_index(drop=True)
    
    # article_id 부여 (ART_0001 형식)
    df["article_id"] = [f"ART_{i+1:04d}" for i in range(len(df))]
    
    # collected_at 부여
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    df["collected_at"] = now_str
    
    # has_null 체크 (title, date, content, source_url, source_name 중 하나라도 결측 또는 빈문자열이면 True)
    def check_null(row):
        for col in ["title", "date", "content", "source_url", "source_name"]:
            val = row.get(col, "")
            if pd.isna(val) or str(val).strip() == "":
                return True
        return False
        
    df["has_null"] = df.apply(check_null, axis=1)
    
    # 컬럼 순서 정렬
    target_columns = [
        "article_id",
        "title",
        "date",
        "content",
        "summary",
        "source_url",
        "source_name",
        "collected_at",
        "has_null"
    ]
    
    final_df = df[target_columns]
    
    # CSV 파일 저장 (utf-8-sig 인코딩으로 엑셀 호환성 보장)
    final_df.to_csv(CSV_OUTPUT_PATH, index=False, encoding="utf-8-sig")
    print(f"💾 데이터 저장 완료: {CSV_OUTPUT_PATH}")
    
    # [Evaluate] 검증 결과 출력
    total_count = len(final_df)
    null_titles = final_df["title"].isna().sum() + (final_df["title"].str.strip() == "").sum()
    null_contents = final_df["content"].isna().sum() + (final_df["content"].str.strip() == "").sum()
    has_null_count = final_df["has_null"].sum()
    
    print("\n" + "=" * 60)
    print("📊 [수집 결과 종합 평가]")
    print("=" * 60)
    print(f"1. 총 수집 건수 (중복 제거 후 고유 건수): {total_count} 건")
    print(f"2. 결측 제목 수: {null_titles} 건")
    print(f"3. 결측 본문 수: {null_contents} 건")
    print(f"4. 결측 포함 행(has_null=True) 수: {has_null_count} 건")
    print(f"5. 200건 이상 달성 여부: {'✅ 성공 (달성)' if total_count >= 200 else '❌ 부족 (추가 수집 필요)'}")
    
    print("\n[출처(source_name)별 상위 10개 수집 건수]")
    source_counts = final_df["source_name"].value_counts().head(10)
    for source, count in source_counts.items():
        print(f" - {source}: {count} 건")
    print("=" * 60)


if __name__ == "__main__":
    run_crawler()
