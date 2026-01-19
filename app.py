import streamlit as st
import google.generativeai as genai
import datetime
from korean_lunar_calendar import KoreanLunarCalendar
import time

# ------------------------------------------------------------------
# [1] 기본 설정 및 UI 구성
# ------------------------------------------------------------------
st.set_page_config(page_title="천휘연의 AI 사주 솔루션", page_icon="🔮", layout="wide")

st.title("🔮 천휘연의 프리미엄 사주 분석기")
st.markdown("---")

# 사이드바: API 키 및 사용자 정보 입력
with st.sidebar:
    st.header("⚙️ 설정 및 정보 입력")
    
    # API 키 입력받기 (보안을 위해 비밀번호처럼 입력)
    api_key = st.text_input("Google API Key를 입력하세요", type="password")
    
    st.markdown("---")
    st.subheader("👤 내담자 정보")
    
    name = st.text_input("이름", value="홍길동")
    gender = st.selectbox("성별", ["여성", "남성"])
    
    # 날짜 및 시간 선택
    col1, col2 = st.columns(2)
    with col1:
        birth_date = st.date_input("생년월일", min_value=datetime.date(1940, 1, 1))
    with col2:
        birth_hour = st.number_input("태어난 시간(0~23시)", min_value=0, max_value=23, value=12)
        
    job = st.text_input("직업", value="직장인")
    marriage = st.selectbox("결혼 여부", ["미혼", "기혼", "이혼/사별"])
    children = st.selectbox("자녀 유무", ["없음", "1명", "2명 이상", "임신 중"])
    
    generate_btn = st.button("🚀 사주 리포트 생성하기", type="primary")

# ------------------------------------------------------------------
# [2] 로직 클래스 (만세력 & 모델)
# ------------------------------------------------------------------
class AutoManse:
    def __init__(self):
        self.calendar = KoreanLunarCalendar()
        self.cheon_gan = ["갑", "을", "병", "정", "무", "기", "경", "신", "임", "계"]
        self.ji_ji = ["자", "축", "인", "묘", "진", "사", "오", "미", "신", "유", "술", "해"]
    
    def get_saju(self, year, month, day, hour):
        self.calendar.setSolarDate(year, month, day)
        gan_idx = (year - 4) % 10
        ji_idx = (year - 4) % 12
        year_pillar = f"{self.cheon_gan[gan_idx]}{self.ji_ji[ji_idx]}"
        
        month_gan_start = (gan_idx % 5) * 2 + 2 
        month_ji_idx = (month + 10) % 12 
        month_gan_idx = (month_gan_start + (month_ji_idx - 2)) % 10
        month_pillar = f"{self.cheon_gan[month_gan_idx]}{self.ji_ji[month_ji_idx]}"

        base = datetime.date(1900, 1, 1)
        target = datetime.date(year, month, day)
        days = (target - base).days
        day_gan_idx = (days + 0) % 10
        day_ji_idx = (days + 10) % 12
        day_pillar = f"{self.cheon_gan[day_gan_idx]}{self.ji_ji[day_ji_idx]}"
        
        time_ji_idx = ((hour + 1) // 2) % 12
        time_gan_start = (day_gan_idx % 5) * 2
        time_gan_idx = (time_gan_start + time_ji_idx) % 10
        time_pillar = f"{self.cheon_gan[time_gan_idx]}{self.ji_ji[time_ji_idx]}"
        
        return {
            "text": f"{year_pillar}년 {month_pillar}월 {day_pillar}일 {time_pillar}시",
            "pillars": [year_pillar, month_pillar, day_pillar, time_pillar]
        }

# 분석 목차 (필요시 수정)
SAJU_CURRICULUM = {
    "1️⃣ 기본 성향 및 기질": ["일간의 본질", "MBTI 추정", "타고난 장단점"],
    "2️⃣ 직업과 재물운": ["천직 추천", "재물 그릇 크기", "돈 모으는 전략"],
    "3️⃣ 연애와 결혼운": ["연애 스타일", "배우자 이미지", "결혼/이별수"],
    "4️⃣ 초구체적 개운법": ["행운의 컬러/숫자", "풍수 인테리어", "귀인 띠"]
}

# ------------------------------------------------------------------
# [3] 실행 로직
# ------------------------------------------------------------------
if generate_btn:
    if not api_key:
        st.error("⚠️ 먼저 사이드바에 Google API Key를 입력해주세요!")
    else:
        try:
            # 모델 설정
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel('gemini-pro') # 안정적인 모델 사용
            
            # 사주 계산
            manse = AutoManse()
            saju_info = manse.get_saju(birth_date.year, birth_date.month, birth_date.day, birth_hour)
            
            # 화면 표시
            st.success(f"✅ {name}님의 사주 명식: {saju_info['text']}")
            
            full_report = f"# 🔮 {name}님의 프리미엄 사주 리포트\n\n"
            full_report += f"- 사주: {saju_info['text']}\n- 직업: {job}\n\n---\n"
            
            # 진행바 설정
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            total_chapters = len(SAJU_CURRICULUM)
            
            # 챕터별 생성
            for idx, (chapter, items) in enumerate(SAJU_CURRICULUM.items()):
                status_text.text(f"⏳ {chapter} 분석 중입니다... (AI가 글을 쓰고 있어요)")
                
                prompt = f"""
                역술가 '천휘연' 페르소나로 분석하세요.
                내담자: {name}({gender}), {birth_date}, {job}, {marriage}, 자녀{children}
                사주: {saju_info['text']}
                주제: {chapter}
                항목: {', '.join(items)}
                형식: 마크다운, 구체적, 따뜻한 조언 말투.
                """
                
                try:
                    response = model.generate_content(prompt)
                    content = response.text
                    
                    # 결과 화면에 출력
                    with st.expander(f"📌 {chapter}", expanded=True):
                        st.markdown(content)
                        
                    full_report += f"## {chapter}\n{content}\n\n---\n"
                    
                except Exception as e:
                    st.error(f"{chapter} 분석 중 오류 발생: {e}")
                
                # 진행률 업데이트
                progress_bar.progress((idx + 1) / total_chapters)
                time.sleep(1)
            
            status_text.text("🎉 분석이 완료되었습니다!")
            
            # 다운로드 버튼
            st.download_button(
                label="📥 리포트 다운로드 (텍스트 파일)",
                data=full_report,
                file_name=f"{name}_사주리포트.md",
                mime="text/markdown"
            )
            
        except Exception as e:
            st.error(f"❌ 오류가 발생했습니다. API 키를 확인해주세요.\n내용: {e}")

else:
    st.info("👈 왼쪽 사이드바에 정보를 입력하고 '리포트 생성' 버튼을 눌러주세요.")
