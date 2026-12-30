import os
import re
import json
import time
import requests
import unicodedata

from pathlib import Path
from difflib import SequenceMatcher

MODEL = "@cf/meta/llama-3.1-8b-instruct"

TOPICS = {
    "스마트폰 꿀팁": [
        "갤럭시 보안 폴더 설정 및 사용법",
        "갤럭시 모드 및 루틴 설정 방법",
        "갤럭시 화면 녹화하는 방법",
        "갤럭시 통화 자동 녹음 설정 방법",
        "갤럭시 와이파이 연결 오류 해결 방법",
        "갤럭시 글자 크기 변경 방법",
        "갤럭시 화면 자동 회전 설정 방법",
        "갤럭시 방해금지 모드 사용법",
        "갤럭시 블루투스 연결 오류 해결 방법",
        "갤럭시 모바일 핫스팟 사용법",
        "갤럭시 키보드 설정 변경 방법",
        "갤럭시 잠금화면 알림 숨기는 방법",
        "갤럭시 사진에서 배경 지우는 방법",
        "갤럭시 퀵쉐어 파일 전송 방법",
        "갤럭시 접근성 기능 활용법"
    ],
    "무료 앱 추천": [
        "구글 포토 사진 검색 활용법",
        "구글 번역 오프라인 사용 방법",
        "구글 지도 오프라인 지도 저장 방법",
        "네이버 지도 즐겨찾기 활용법",
        "무료 PDF 파일 합치기 방법",
        "무료 PDF 파일 용량 줄이는 방법",
        "구글 문서 공동 편집 방법",
        "구글 스프레드시트 가계부 만드는 방법",
        "구글 태스크 할 일 관리 방법",
        "무료 이미지 편집 앱 활용법",
        "무료 비밀번호 관리 앱 선택 방법",
        "무료 영상 편집 앱 활용법"
    ],
    "AI 활용법": [
        "챗GPT 면접 준비 활용 방법",
        "챗GPT 엑셀 함수 질문하는 방법",
        "챗GPT 회의록 정리하는 방법",
        "챗GPT 블로그 제목 만드는 방법",
        "챗GPT 자기소개서 작성 활용법",
        "챗GPT 외국어 메뉴 번역 방법",
        "챗GPT 긴 문서 요약하는 방법",
        "챗GPT 일주일 식단 계획 방법",
        "챗GPT 공부 계획표 만드는 방법",
        "챗GPT 고객 응대 문구 작성 방법",
        "챗GPT 사진 설명 활용 방법",
        "챗GPT 업무 체크리스트 만드는 방법"
    ],
    "생활비 절약": [
        "냉장고 전기 사용량 줄이는 방법",
        "대기전력 줄이는 멀티탭 사용법",
        "세탁기 전기요금 절약 방법",
        "장보기 예산 관리 방법",
        "자동차 보험 갱신 전 확인 방법",
        "관리비 고지서 항목 확인 방법",
        "휴면예금 조회 방법",
        "카드 포인트 통합조회 방법",
        "수도요금 절약하는 방법",
        "인터넷 약정 만료 확인 방법",
        "알뜰폰 요금제 비교 방법",
        "중고 가전 구매 전 확인 방법"
    ],
    "무자본 부업": [
        "티스토리 블로그 시작하는 방법",
        "무료 디자인 도구 활용 부업 준비 방법",
        "전자책 목차 만드는 방법",
        "중고 물품 판매 사진 촬영 방법",
        "디지털 템플릿 제작 준비 방법",
        "블로그 검색 유입 확인 방법",
        "무료 포트폴리오 만드는 방법",
        "온라인 재능 판매 준비 방법"
    ],
    "AI 프로젝트": [
        "깃허브 페이지 무료 홈페이지 만들기",
        "클라우드플레어 페이지 홈페이지 배포 방법",
        "깃허브 액션 예약 실행 설정 방법",
        "텔레그램 알림 봇 만드는 방법",
        "AI 이미지 자동 생성 시스템 만들기",
        "무료 웹사이트 방문자 분석 방법",
        "웹사이트 사이트맵 만드는 방법",
        "웹사이트 이미지 최적화 방법"
    ],
    "보이스피싱": [
        "해외 결제 승인 사칭 문자 대처법",
        "정부 지원금 사칭 문자 구별법",
        "중고거래 안전결제 사칭 피해 예방법",
        "건강검진 안내 사칭 문자 대처법",
        "교통 범칙금 사칭 문자 구별법",
        "국세청 세금 환급 사칭 문자 예방법",
        "모바일 상품권 사칭 문자 대처법",
        "가짜 고객센터 전화번호 구별법",
        "은행 계좌 동결 사칭 전화 대처법",
        "원격제어 앱 설치 요구 대처법",
        "메신저 계정 도용 피해 예방법",
        "구인구직 사칭 금융사기 예방법",
        "공공기관 과태료 사칭 문자 대처법",
        "휴대폰 개통 사칭 전화 구별법",
        "개인정보 유출 사칭 전화 대처법",
        "가짜 금융감독원 전화 구별법",
        "가짜 쇼핑몰 환불 문자 대처법",
        "통신사 요금 미납 사칭 문자 예방법",
        "연말정산 환급 안내 사칭 문자 구별법",
        "공항 수하물 보관료 요구 문자 대처법",
        "아파트 관리비 연체 사칭 문자 예방법",
        "결혼식 사진 공유 링크 사칭 문자 구별법",
        "장례식장 조의금 계좌 변경 사기 예방법",
        "대학 등록금 납부 계좌 변경 사기 대처법",
        "전세계약 집주인 사칭 월세 송금 사기 예방법",
        "택시 분실물 반환비 요구 전화 대처법",
        "도서관 연체료 납부 사칭 문자 구별법",
        "반려동물 실종 제보 사례금 사기 예방법",
        "회사 대표 사칭 긴급 이체 요청 대처법",
        "병원 진료비 환급 사칭 전화 구별법",
        "공연 티켓 양도 보증금 사기 예방법",
        "호텔 예약 취소 협박 결제 문자 대처법",
        "무료 체험단 선입금 요구 사기 구별법",
        "지역화폐 잔액 소멸 사칭 문자 예방법",
        "전기 공급 중단 사칭 전화 대처법",
        "보험금 미수령 안내 사칭 전화 구별법",
        "자동차 검사 예약 사칭 문자 예방법",
        "우체국 등기 수령 장소 변경 사칭 전화 대처법",
        "법원 출석 요구 사칭 이메일 구별법",
        "여권 재발급 수수료 사칭 문자 대처법",
        "기부단체 후원금 계좌 사칭 사기 예방법",
        "소상공인 단체 주문 대리 구매 사기 대처법",
        "군인 사칭 물품 대납 요구 구별법",
        "학원비 입금 계좌 변경 문자 확인 방법",
        "고속도로 미납 통행료 납부 사칭 문자 구별법",
        "주차 위반 차량 이동 요청 링크 대처법",
        "항공권 환불 대행 사칭 전화 예방법",
        "휴대폰 분실 위치 확인 사칭 문자 대처법"
    ]
}

SEASONAL = {
    12: [
        "겨울철 수도관 동파 예방 방법",
        "연말정산 간소화 자료 준비 방법",
        "겨울철 자동차 배터리 관리 방법"
    ],
    1: [
        "새해 생활비 예산 세우는 방법",
        "겨울철 실내 습도 관리 방법"
    ],
    2: [
        "설 명절 지출 예산 관리 방법",
        "겨울철 결로 예방 방법"
    ],
    3: [
        "봄철 미세먼지 확인 방법",
        "이사 전 공과금 정산 방법"
    ],
    6: [
        "여름철 에어컨 필터 청소 방법"
    ],
    7: [
        "에어컨 전기요금 절약 방법"
    ],
    8: [
        "여름철 냉방비 관리 방법"
    ],
    9: [
        "추석 명절 장보기 예산 관리 방법"
    ],
    11: [
        "겨울철 보일러 사용 전 점검 방법"
    ]
}

EXISTING = """
챗GPT 무료 활용법
갤럭시 저장공간 관리
QR 다국어 메뉴판
스마트폰 문서 스캔
정기결제 해지
스팸 문자 차단
구글 렌즈
어카운트인포
갤럭시 분실 기기 찾기
챗GPT 가계부
갤럭시 배터리 절약
겨울철 난방비 절약
갤럭시 데이터 절약
구글 킵 메모 활용법
챗GPT 여행 계획
전기요금 사용량 확인
갤럭시 사진 자동 백업
챗GPT 이메일 작성
구글 캘린더 일정 관리
통신비 절약
갤럭시 앱 권한 관리
챗GPT 영어 공부
갤럭시 보안 업데이트
자동차 주유비 절약
구글 드라이브 파일 정리
챗GPT 냉장고 식재료 요리
갤럭시 긴급 연락처 설정
외식비 식비 관리
검찰 경찰 사칭
저금리 대환대출 사기
가족 사칭 문자
택배 스미싱
카드 발급 사칭
부고 청첩장 스미싱
악성 앱 설치 유도
AI 음성 가족 사칭
투자 리딩방 사기
송금 피해 즉시 대처
""".strip().splitlines()


def normalize(text):
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(
        r"방법|사용법|활용법|예방법|대처법|구별법",
        "",
        text
    )
    return re.sub(r"[\W_]+", "", text.lower())


def duplicate(title, history):
    current = normalize(title)

    for old in history:
        previous = normalize(old)

        if current == previous:
            return True

        if min(len(current), len(previous)) >= 6:
            if current in previous or previous in current:
                return True

        if SequenceMatcher(
            None, current, previous
        ).ratio() >= 0.78:
            return True

    return False


def load_history():
    history = list(EXISTING)

    for path in Path("daily").glob("*/plan.json"):
        try:
            data = json.loads(
                path.read_text(encoding="utf-8")
            )

            for post in data.get("posts", {}).values():
                title = post.get("title", "")
                if title:
                    history.append(title)

        except Exception as error:
            print("History warning:", error)

    for path in Path("daily").glob("*/topics.json"):
        try:
            rows = json.loads(
                path.read_text(encoding="utf-8")
            )

            for row in rows:
                if row and len(row) == 6:
                    history.append(row[1])

        except Exception as error:
            print("Cache warning:", error)

    return list(dict.fromkeys(history))


def call_ai(prompt):
    account = os.environ["CF_ACCOUNT_ID"]
    token = os.environ["CF_API_TOKEN"]

    url = (
        "https://api.cloudflare.com/client/v4/accounts/"
        + account
        + "/ai/run/"
        + MODEL
    )

    response = requests.post(
        url,
        headers={
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json"
        },
        json={
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a Korean practical blog editor. "
                        "Follow the exact requested format. "
                        "Never invent product features."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 800,
            "temperature": 0.4
        },
        timeout=90
    )

    response.raise_for_status()

    data = response.json()

    if not data.get("success"):
        raise RuntimeError("Cloudflare AI failed")

    result = data["result"]

    if "choices" in result:
        return result["choices"][0]["message"]["content"]

    if "response" in result:
        return result["response"]

    raise RuntimeError("Unknown AI response")


def parse_fields(raw):
    fields = {}

    for line in raw.splitlines():
        line = line.strip().replace("**", "")

        match = re.match(
            r"^(TITLE|P1|P2|P3|IMG1|IMG2|IMG3|IMG4)"
            r"\s*[:：]\s*(.+)$",
            line,
            re.IGNORECASE
        )

        if match:
            fields[match.group(1).upper()] = (
                match.group(2).strip()
            )

    return fields


def clean_korean(value):
    if not re.search(r"[가-힣]", value):
        return False

    for char in value:
        if ord(char) > 127 and char.isalpha():
            if not re.match(r"[가-힣ㄱ-ㅎㅏ-ㅣ]", char):
                return False

    return True


def valid_title(title, history):
    if not 10 <= len(title) <= 65:
        return False

    if not clean_korean(title):
        return False

    if duplicate(title, history):
        return False

    banned = [
        "가상 보안 장치",
        "무조건",
        "100% 수익",
        "완벽한",
        "돈 버는 비밀",
        "기적",
        "스마트한 습관"
    ]

    if any(word in title for word in banned):
        return False

    endings = [
        "방법",
        "사용법",
        "활용법",
        "대처법",
        "예방법",
        "구별법"
    ]

    return any(
        title.endswith(word)
        for word in endings
    )


def select_title(category, history, day):
    candidates = list(TOPICS[category])

    if category == "생활비 절약":
        candidates = (
            SEASONAL.get(day.month, [])
            + candidates
        )

    for title in candidates:
        if valid_title(title, history):
            return title

    # Search local alternatives before consuming any text inference.
    if category == "보이스피싱":
        for scenario in ("재난 구호금", "국민연금 미수령액", "세관 통관료", "도시가스 안전점검",
                         "렌터카 사고 합의금", "건강보험료 정산", "온라인 강의 환불", "철도 승차권 취소"):
            for angle in ("사칭 문자 링크 구별법", "사칭 전화로 인증번호를 요구할 때 대처법"):
                title = f"{scenario} {angle}"
                if valid_title(title, history):
                    return title

    for attempt in range(3):
        try:
            prompt = (
                f"카테고리: {category}\n"
                f"현재 월: {day.month}월\n"
                "매번 다른 상황에 맞춘 구체적인 한국어 검색형 제목을 5개 작성한다.\n"
                "실제 존재하는 서비스나 생활 문제를 선택한다.\n"
                "방법, 사용법, 대처법, 예방법 중 하나로 끝낸다.\n"
                "보이스피싱은 피해 예방과 신고 중심이다.\n"
                "수익 보장, 허위 기능, 범죄 실행 설명 금지.\n"
                "기존 주제와 내용이 겹치면 안 된다.\n"
                "각 줄마다 TITLE: 제목 형식으로만 출력한다.\n"
                "기존 주제:\n"
                + "\n".join(history[-120:])
            )

            for line in call_ai(prompt).splitlines():
                title = parse_fields(line).get("TITLE", "")
                if valid_title(title, history):
                    return title

        except Exception as error:
            print("Title warning:", str(error)[:150])

        time.sleep(2)

    raise RuntimeError(
        "No unused valid title for " + category
    )


# v2: Concrete photo scenes only; editorial points are research prompts, not facts.
PHOTO_KEYS = ("cover", "body1", "body2")
PHOTO_POLICY = "editorial-photo-v2"

# Ordered topic-specific physical contexts. No generated product UI or instructions.
SCENE_THEMES = [
    (r"자동차|주유|운전|연비", "a parked car exterior on a quiet residential street and car keys", "a driver standing beside a parked car", "a car owner discussing maintenance at an auto service reception desk"),
    (r"수도관|보일러|난방|결로|습도|에어컨", "a comfortable Korean apartment interior with a window", "a resident looking around their room in daylight", "a resident discussing home maintenance beside a closed notebook"),
    (r"냉장고|식재료|장보기|외식|식비|식단|요리", "fresh groceries and kitchen utensils on a home counter", "a shopper arranging groceries at home", "a household member planning meals beside a notebook"),
    (r"보험|관리비|전기요금|수도요금|통신비|예산|카드 포인트|휴면예금|알뜰폰|약정|생활비|세금|연말정산", "a household finance desk with a calculator, plain envelopes and notebook", "a Korean adult organizing household paperwork", "a person reviewing a budget at a tidy table"),
    (r"지도|여행", "a traveler with a small backpack and folded map beside a smartphone", "a traveler preparing belongings at home", "a traveler planning a route at a cafe table"),
    (r"번역|외국어|영어|메뉴", "language study books, headphones and a notebook beside a laptop", "a Korean adult practicing a conversation at a study desk", "a learner reviewing notes beside a closed dictionary"),
    (r"면접|자기소개서|구직|포트폴리오|재능 판매", "a professional desk with a laptop and plain folders", "a person preparing for an interview or professional meeting", "a person arranging personal work materials"),
    (r"블로그|전자책|글쓰기|제목|문서 요약|회의록|이메일|응대|체크리스트", "a writer's desk with a laptop, pen and closed notebook", "a writer brainstorming with paper turned away", "a person reviewing and organizing drafts at a quiet desk"),
    (r"사진|이미지|디자인|영상 편집|배경 지우", "printed photographs, a camera and laptop on a creative workspace", "a person sorting physical photo prints", "a creator reviewing a photo collection at a desk"),
    (r"문서|PDF|엑셀|스프레드시트|가계부|파일|드라이브|백업", "a laptop, plain document folders and a small external drive", "a person organizing paper folders at a desk", "a person consulting a reference notebook beside a laptop"),
    (r"캘린더|일정|공부|할 일|태스크|루틴", "a planning desk with a closed planner, pen and smartphone", "a person preparing daily planning or study materials", "a person reviewing their own plans beside a notebook"),
    (r"중고", "secondhand household items on a clean tabletop", "a person examining an item's exterior", "a person preparing an item for collection"),
    (r"와이파이|핫스팟|인터넷", "a home wireless router and smartphone on a shelf", "a person standing near a home router without touching cables", "a person consulting a handbook beside their device"),
    (r"블루투스", "wireless earbuds and a smartphone on a tidy table", "a person preparing earbuds for everyday use", "a person consulting device instructions"),
    (r"보안 폴더|권한|개인정보|비밀번호|보안 업데이트|잠금|접근성|긴급 연락처", "a smartphone and a closed personal notebook on a private home desk", "a person handling their own phone in a quiet private setting", "a person putting personal belongings away securely"),
    (r"화면 녹화|통화|방해금지|알림|키보드|화면 자동 회전|글자 크기", "a smartphone and wireless headphones on a quiet desk", "a person using their own phone comfortably in a home setting", "a person setting the smartphone face down beside a notebook"),
    (r"배터리|충전", "a smartphone beside an unplugged charger on a table", "a person holding a smartphone with its back toward the viewer", "a person setting a device down for everyday care"),
    (r"웹사이트|깃허브|클라우드플레어|텔레그램|홈페이지|사이트맵|프로젝트|자동 생성", "a developer workspace with laptop and closed notebook", "a person working at a computer from behind", "a person reviewing a project plan at a desk"),
]

CATEGORY_THEMES = {
    "스마트폰 꿀팁": ("a smartphone on a Korean home desk", "a person using a smartphone seen from behind the device", "a person consulting a closed device handbook"),
    "무료 앱 추천": ("a smartphone and laptop in a home workspace", "a person preparing digital work materials", "a person organizing relevant physical notes"),
    "AI 활용법": ("a laptop and notebook in a Korean home office", "a person working at a laptop seen from the back", "a person reviewing plain notes beside a laptop"),
    "생활비 절약": ("a household table with calculator and plain envelopes", "a person organizing household items", "a person reviewing a budget beside a notebook"),
    "무자본 부업": ("a small home workspace with laptop and folders", "a person organizing work materials", "a person preparing a realistic work plan"),
    "AI 프로젝트": ("a developer desk with a laptop and notebook", "a person planning a small computer project", "a person reviewing project materials"),
}

VOICE_THEMES = [
    (r"택배|배송", "an unopened plain parcel on a home table"),
    (r"건강|검진|병원", "a plain appointment envelope beside a smartphone"),
    (r"카드|은행|계좌|송금|결제|대출|환급|금융|투자", "a plain wallet, closed document folder and smartphone"),
    (r"구인|구직", "a closed resume folder and smartphone beside a notebook"),
    (r"쇼핑|중고|상품권", "an unbranded shopping bag on a table"),
    (r"가족|메신저|음성", "a family living room with a smartphone on a table"),
    (r"정부|국세청|공공|과태료|범칙금|지원금", "a plain unopened envelope and smartphone"),
]

def fallback_content(category, title):
    if category == "보이스피싱":
        context = next((scene for pattern, scene in VOICE_THEMES if re.search(pattern, title)),
                       "a smartphone and plain notebook on a Korean home table")
        points = [
            "의심스러운 연락에서 주의할 위험 신호",
            "독립적으로 찾은 공식 연락처로 사실 확인",
            "추가 피해 방지와 상황별 신고 방법"
        ]
        prompts = [
            f"Wide editorial photograph of a concerned Korean adult at home, {context}, holding a phone with its back facing the camera",
            f"Medium candid photograph of a Korean adult pausing a phone interaction and setting the device face down, {context}",
            "Side view of a Korean adult calmly contacting legitimate support using a phone held to their ear, closed notebook on the table"
        ]
    else:
        theme = next(((cover, first, second) for pattern, cover, first, second in SCENE_THEMES
                      if re.search(pattern, title)), CATEGORY_THEMES[category])
        points = [
            "주제와 관련된 이용 조건 또는 현재 상황 확인",
            "공식 안내에 근거한 활용 방법과 사례",
            "실행 전후 확인 사항과 주의점"
        ]
        prompts = [
            f"Wide editorial establishing photograph of {theme[0]}",
            f"Medium candid editorial photograph of {theme[1]}",
            f"Distinct side-angle editorial photograph of {theme[2]}"
        ]
    return [category, title, *points, ";".join(prompts)]


def generate_content(category, title):
    # Avoid invented app features, fake messages and inaccurate advice.
    # No extra text-model call is required for image planning.
    return fallback_content(category, title)


def generate_topics(day):
    folder = Path("daily") / day.isoformat()
    folder.mkdir(parents=True, exist_ok=True)

    cache = folder / "topics.json"

    rows = [None] * 3
    if cache.exists():
        saved = json.loads(cache.read_text(encoding="utf-8"))
        if not isinstance(saved, list) or len(saved) != 3:
            raise RuntimeError("Invalid cached topics")
        rows = saved

    history = load_history()

    rotation = [
        "스마트폰 꿀팁",
        "무료 앱 추천",
        "AI 활용법",
        "생활비 절약",
        "무자본 부업",
        "AI 프로젝트"
    ]

    index = day.toordinal() % len(rotation)

    categories = [
        rotation[index],
        rotation[(index + 1) % len(rotation)],
        "보이스피싱"
    ]

    for i, category in enumerate(categories):
        try:
            if rows[i] is not None:
                category, title = rows[i][:2]
            else:
                title = select_title(category, history, day)
            rows[i] = generate_content(category, title)
            history.append(title)
            print("Selected:", category, title)
        except Exception as exc:
            rows[i] = None
            print(f"::warning::Topic {category} pending ({type(exc).__name__})")

    temp = cache.with_suffix(".tmp")

    temp.write_text(
        json.dumps(
            rows,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    temp.replace(cache)

    print("Topics available:", sum(bool(row) for row in rows))

    return rows
