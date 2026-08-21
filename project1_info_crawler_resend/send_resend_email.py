"""
Resend 이메일 발송 모듈 (send_resend_email.py)
- .env 파일에서 환경변수를 로드하여 이메일을 발송합니다.
- RESEND_API_KEY 가 없거나 ENABLE_REAL_EMAIL_SEND=false 이면 실제 메일을 발송하지 않고
  Preview Mode 안내를 출력합니다.
"""

import os
import sys
import uuid
import logging
from datetime import datetime
import pandas as pd
from dotenv import load_dotenv

# .env 환경변수 로드
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

REPORTS_DIR = os.path.join(BASE_DIR, "reports")
LOGS_DIR = os.path.join(BASE_DIR, "logs")

os.makedirs(REPORTS_DIR, exist_ok=True)
os.makedirs(LOGS_DIR, exist_ok=True)

HTML_REPORT_PATH = os.path.join(REPORTS_DIR, "email_preview.html")
TXT_REPORT_PATH = os.path.join(REPORTS_DIR, "email_preview.txt")
SEND_LOG_PATH = os.path.join(REPORTS_DIR, "resend_send_log.csv")
ERROR_LOG_PATH = os.path.join(LOGS_DIR, "resend_error_log.txt")

# 에러 로깅 설정
logger = logging.getLogger("ResendLogger")
logger.setLevel(logging.INFO)
file_handler = logging.FileHandler(ERROR_LOG_PATH, encoding="utf-8")
file_handler.setLevel(logging.WARNING)
formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
file_handler.setFormatter(formatter)
if not logger.handlers:
    logger.addHandler(file_handler)


def log_send_result(recipient: str, subject: str, status: str, resend_id: str = "", error_message: str = ""):
    """발송 결과를 reports/resend_send_log.csv 에 추가 기록합니다."""
    log_entry = {
        "send_id": f"SEND_{uuid.uuid4().hex[:8].upper()}",
        "recipient": recipient,
        "subject": subject,
        "status": status,
        "resend_id": resend_id,
        "sent_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "error_message": error_message
    }
    
    df_new = pd.DataFrame([log_entry])
    if os.path.exists(SEND_LOG_PATH):
        try:
            df_existing = pd.read_csv(SEND_LOG_PATH, encoding="utf-8-sig")
            df_combined = pd.concat([df_existing, df_new], ignore_index=True)
        except Exception:
            df_combined = df_new
    else:
        df_combined = df_new
        
    df_combined.to_csv(SEND_LOG_PATH, index=False, encoding="utf-8-sig")


def send_policy_news_email() -> dict:
    print("=" * 65)
    print("📬 [이메일 리포트 발송 시스템] send_resend_email.py 실행")
    print("=" * 65)
    
    # 1. 환경변수 읽기
    api_key = os.getenv("RESEND_API_KEY", "").strip()
    from_email = os.getenv("SENDER_EMAIL", "onboarding@resend.dev").strip()
    to_email = os.getenv("RECEIVER_EMAIL", "").strip()
    enable_real_send_str = os.getenv("ENABLE_REAL_EMAIL_SEND", "false").strip().lower()
    enable_real_send = enable_real_send_str in ("true", "1", "yes", "y")
    
    now = datetime.now()
    subject = f"🚀 [AI & DX 브리핑] {now.year}년 {now.month:02d}월 {now.day:02d}일 핵심 정책·기술 리포트"
    
    # 2. 리포트 본문 파일 확인
    if not os.path.exists(HTML_REPORT_PATH):
        err_msg = f"이메일 리포트 파일({HTML_REPORT_PATH})이 없습니다. 먼저 email_report_builder.py 를 실행해주세요."
        print(f"❌ {err_msg}")
        logger.error(err_msg)
        return {"success": False, "error": err_msg}
        
    with open(HTML_REPORT_PATH, "r", encoding="utf-8") as f:
        html_content = f.read()
        
    text_content = ""
    if os.path.exists(TXT_REPORT_PATH):
        with open(TXT_REPORT_PATH, "r", encoding="utf-8") as f:
            text_content = f.read()

    # 3. Preview Mode 조건 검사 (API 키가 없거나 ENABLE_REAL_EMAIL_SEND=false 인 경우)
    is_preview_mode = (
        not enable_real_send or
        not api_key or
        api_key == "re_your_api_key_here" or
        api_key.startswith("re_your_api_key")
    )
    
    if is_preview_mode:
        print("\n🔍 [PREVIEW MODE - 발송 대기/미리보기 안내]")
        print("-----------------------------------------------------------------")
        if not enable_real_send:
            print(" ⚠️  ENABLE_REAL_EMAIL_SEND 설정이 'false' 입니다. (실제 메일 발송 안 함)")
        if not api_key or "your_api_key" in api_key:
            print(" ⚠️  RESEND_API_KEY 가 설정되지 않았거나 예시 키 상태입니다.")
            
        print(f"\n 📄 생성된 HTML 리포트: {HTML_REPORT_PATH}")
        print(f" 📄 생성된 TXT 리포트: {TXT_REPORT_PATH}")
        print(f" 📨 예상 발신자: {from_email}")
        print(f" 📨 예상 수신자: {to_email if to_email else '(미설정)'}")
        print(f" 📌 메일 제목: {subject}")
        print("\n 💡 [실제 메일 발송 방법]")
        print("   1. .env.example 파일을 복사하여 .env 파일을 생성하세요.")
        print("   2. RESEND_API_KEY 에 Resend에서 발급받은 실제 API 키(re_...)를 입력하세요.")
        print("   3. RECEIVER_EMAIL 에 수신할 이메일 주소를 입력하세요.")
        print("   4. ENABLE_REAL_EMAIL_SEND=true 로 변경한 후 다시 실행하세요.")
        print("-----------------------------------------------------------------")
        
        # 미리보기 이력 기록
        log_send_result(
            recipient=to_email or "preview_mode@example.com",
            subject=subject,
            status="PREVIEW_MODE",
            error_message="Preview mode active (ENABLE_REAL_EMAIL_SEND=false or RESEND_API_KEY missing)"
        )
        print("💾 발송 이력 파일(PREVIEW_MODE 기록 완료): reports/resend_send_log.csv")
        print("=" * 65)
        return {"success": True, "mode": "preview", "status": "PREVIEW_MODE"}

    # 4. 수신자 이메일 유효성 검사
    if not to_email or "@" not in to_email:
        err_msg = "RECEIVER_EMAIL 이 설정되지 않았거나 올바른 이메일 형식이 아닙니다."
        print(f"\n❌ [오류] {err_msg}")
        logger.error(err_msg)
        log_send_result(recipient=str(to_email), subject=subject, status="FAILED", error_message=err_msg)
        print("=" * 65)
        return {"success": False, "error": err_msg}

    # 5. Resend API 실제 이메일 발송
    try:
        import resend
        resend.api_key = api_key
        
        print("\n🚀 [실제 메일 발송 진행 중...]")
        print(f" - 발신자: {from_email}")
        print(f" - 수신자: {to_email}")
        print(f" - 제목: {subject}")
        
        params = {
            "from": from_email,
            "to": [to_email],
            "subject": subject,
            "html": html_content,
        }
        if text_content:
            params["text"] = text_content
            
        response = resend.Emails.send(params)
        resend_id = response.get("id", "resend_ok") if isinstance(response, dict) else getattr(response, "id", "resend_ok")
        
        print(f"\n🎉 [성공] 이메일이 Resend 서버를 통해 성공적으로 발송되었습니다!")
        print(f" 🔑 Resend 메시지 ID: {resend_id}")
        log_send_result(recipient=to_email, subject=subject, status="SUCCESS", resend_id=resend_id)
        print(f" 💾 발송 로그 파일: {SEND_LOG_PATH}")
        print("=" * 65)
        return {"success": True, "mode": "real", "id": resend_id}

    except Exception as e:
        err_msg = str(e)
        print(f"\n❌ [오류] 이메일 발송 중 오류가 발생했습니다: {err_msg}")
        logger.error(f"Resend email send error: {err_msg}")
        log_send_result(recipient=to_email, subject=subject, status="FAILED", error_message=err_msg)
        print(f" 💾 에러 로그 기록: {ERROR_LOG_PATH}")
        print("=" * 65)
        return {"success": False, "error": err_msg}


if __name__ == "__main__":
    send_policy_news_email()
