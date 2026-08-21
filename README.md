# 📋 AI & DX 핵심 정책·기술 자동 큐레이션 및 실무 브리핑 시스템

본 프로젝트는 **AI, 생성형 AI, 자동화(RPA), 클라우드, 데이터, 정보보안, 디지털 전환(DX)** 분야의 최신 뉴스와 정책 문서를 합법적인 공개 RSS 피드를 통해 자동 수집하고, 텍스트 정제 및 가중치 추천 알고리즘을 거쳐 **실무 보고용 이메일 뉴스레터(TOP 10)** 및 **Streamlit 인터랙티브 웹 대시보드**를 제공하는 엔드투엔드(End-to-End) 데이터 파이프라인 솔루션입니다.

---

## 📂 1. 최종 산출물 목록 (Project Structure)

```text
project1_info_crawler_resend/
├── app/
│   └── streamlit_app.py               # 🚀 실무 브리핑 웹 대시보드 (Streamlit)
├── data/
│   ├── raw/
│   │   └── crawled_policy_news.csv    # 📥 1단계: 크롤러 원시 수집 데이터 (1,003건)
│   └── processed/
│       ├── cleaned_policy_news.csv    # 🧹 2단계: 정제 및 유사 중복 제거 데이터 (956건)
│       └── recommended_policy_news.csv# 🏆 3단계: AI 가중치 추천 상위 기사 (TOP 20)
├── reports/
│   ├── email_preview.html             # 🌐 4단계: 실무 보고용 반응형 HTML 뉴스레터 (TOP 10)
│   ├── email_preview.txt              # 📝 4단계: 텍스트 이메일 리포트 (TOP 10)
│   └── resend_send_log.csv            # 📜 5단계: Resend 이메일 발송 이력 로그
├── logs/
│   ├── crawler_error_log.txt          # 크롤러 실행 에러 로그
│   └── resend_error_log.txt           # Resend 메일 발송 에러 로그
├── crawler.py                         # [1단계] 공개 RSS 뉴스 수집 스크립트
├── cleaner.py                         # [2단계] 결측치 필터링 & 유사 중복 제거 스크립트
├── recommender.py                     # [3단계] 7대 핵심 테마 가중치 추천 스크립트
├── email_report_builder.py            # [4단계] 실무 보고용 리포트 생성 스크립트
├── send_resend_email.py               # [5단계] Resend API 이메일 발송 스크립트
├── requirements.txt                   # 파이썬 필수 패키지 목록
├── .env.example                       # 환경변수 설정 템플릿 (보안 가이드)
└── README.md                          # 프로젝트 종합 매뉴얼 (본 문서)
```

---

## 🚀 2. 초보자를 위한 단계별 실행 방법

### Step 1. 필수 라이브러리 설치
터미널을 열고 프로젝트 폴더로 이동한 뒤 아래 명령어를 실행합니다.
```bash
pip install -r requirements.txt
```

---

### Step 2. 환경변수 설정 (`.env`)
1. `.env.example` 파일을 복사하여 `.env` 파일을 생성합니다.
2. [Resend 웹사이트](https://resend.com)에서 발급받은 API 키를 입력합니다.

```env
# 1. Resend API Key (re_로 시작)
RESEND_API_KEY=re_your_api_key_here

# 2. 발신자 이메일 (기본 테스트 발신 계정)
SENDER_EMAIL=onboarding@resend.dev

# 3. 수신자 이메일 (실습용 본인 이메일 주소)
RECEIVER_EMAIL=your_email@example.com

# 4. 실제 발송 여부 (true: 실제 발송, false: Preview Mode 안전 모의 발송)
ENABLE_REAL_EMAIL_SEND=true
```

> ⚠️ **보안 주의**: 실제 API 키가 포함된 `.env` 파일은 GitHub 등 외부에 절대 공유하거나 ZIP 압축 시 포함하지 마세요!

---

### Step 3. 데이터 파이프라인 단계별 실행

터미널에서 아래 순서대로 명령어를 실행합니다:

```bash
# [1단계] 데이터 수집 (1,000건 이상 공개 RSS 수집)
python crawler.py

# [2단계] 데이터 정제 (광고성 문구 및 유사 중복 기사 제거)
python cleaner.py

# [3단계] 추천 점수 계산 (AI 가중치 기반 TOP 20 산출)
python recommender.py

# [4단계] 실무 보고용 이메일 리포트 생성 (TOP 10 표/카드 템플릿)
python email_report_builder.py

# [5단계] Resend 이메일 발송 (또는 Preview Mode 안내)
python send_resend_email.py
```

---

### Step 4. 인터랙티브 웹 대시보드 실행 (Streamlit)
모든 과정을 마우스 클릭 한 번으로 시각화하고 제어할 수 있습니다.
```bash
streamlit run app/streamlit_app.py
```

---

## 📊 3. 실습 성공 / 실패 판정 기준표

각 단계별 정상 동작 여부와 점검 지표는 다음과 같습니다.

| 단계 | 실행 스크립트 | 성공 판정 기준 (PASS) | 실패 판정 및 원인 (FAIL) | 조치 방법 |
| :---: | :--- | :--- | :--- | :--- |
| **1. 수집** | `crawler.py` | • 고유 기사 200건 이상 (실제 **1,003건** 달성)<br>• 결측 제목/본문 0건<br>• `crawled_policy_news.csv` 생성 | • 200건 미만 수집<br>• 네트워크 연결 에러 발생 | • 인터넷 연결 확인<br>• `crawler_error_log.txt` 확인 |
| **2. 정제** | `cleaner.py` | • 유사 중복 및 광고 문구 제거<br>• `cleaned_policy_news.csv` 생성 (**956건**) | • 파일 미생성 또는 데이터 손실 | • `crawled_policy_news.csv` 유무 확인 |
| **3. 추천** | `recommender.py` | • 추천 점수 정상 산출 (최고 25점)<br>• `recommended_policy_news.csv` 생성 (**TOP 20**) | • 점수 미계산 또는 빈 파일 | • 키워드 매칭 로직 및 정제 데이터 점검 |
| **4. 리포트** | `email_report_builder.py` | • `reports/email_preview.html` 생성 (TOP 10 표/카드)<br>• `reports/email_preview.txt` 생성 | • HTML 렌더링 깨짐 또는 파일 미생성 | • `reports` 폴더 권한 및 템플릿 확인 |
| **5. 발송** | `send_resend_email.py` | • **실제 발송**: Resend ID 생성 & 수신함 도착<br>• **미리보기**: Preview Mode 안내 정상 출력<br>• `resend_send_log.csv` 기록 | • `403 Forbidden` (수신자 불일치)<br>• `No module named 'resend'`<br>• API 키 미설정 에러 | • `.env` 파일의 `RESEND_API_KEY` 확인<br>• `pip install resend` 재설치 |
| **6. 대시보드** | `app/streamlit_app.py` | • 브라우저(`localhost:8501`) 정상 오픈<br>• 지표, 표, 카드, HTML 미리보기 정상 렌더링 | • Streamlit 실행 오류 | • `pip install streamlit` 설치 확인 |

---

## 📜 4. 최종 실행 로그 요약

- **크롤러 수집 결과**: 총 1,003건 고유 기사 수집 완료 (결측 0건)
- **정제 결과**: 유사 중복 47건 제거 후 956건 정제 완료
- **추천 결과**: 7대 테마 가중치 기반 TOP 20 선정 (최고 점수 25.0점)
- **리포트 빌드**: 진한 남색 헤더, 연회색 카드, 초록 배지 디자인의 TOP 10 실무 보고서 생성 완료
- **Resend 발송 이력**: 
  - 메시지 ID: `47d8c8b1-bf5d-43e8-a54a-e4095d07b230`
  - 발송 상태: `SUCCESS` (성공)
  - 기록 위치: `reports/resend_send_log.csv`
