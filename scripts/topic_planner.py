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
        "통신사 요금 미납 사칭 문자 예방법"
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
                if len(row) == 6:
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

    for attempt in range(3):
        try:
            prompt = (
                f"카테고리: {category}\n"
                f"현재 월: {day.month}월\n"
                "구체적인 한국어 검색형 제목 하나를 작성한다.\n"
                "실제 존재하는 서비스나 생활 문제를 선택한다.\n"
                "방법, 사용법, 대처법, 예방법 중 하나로 끝낸다.\n"
                "보이스피싱은 피해 예방과 신고 중심이다.\n"
                "수익 보장, 허위 기능, 범죄 실행 설명 금지.\n"
                "기존 주제와 내용이 겹치면 안 된다.\n"
                "TITLE: 제목 형식으로 한 줄만 출력한다.\n"
                "기존 주제:\n"
                + "\n".join(history[-120:])
            )

            fields = parse_fields(call_ai(prompt))
            title = fields.get("TITLE", "")

            if valid_title(title, history):
                return title

        except Exception as error:
            print("Title warning:", str(error)[:150])

        time.sleep(2)

    raise RuntimeError(
        "No unused valid title for " + category
    )


def fallback_content(category, title):
    if category == "보이스피싱":
        points = [
            "의심스러운 연락의 특징 확인",
            "공식 기관이나 업체를 통해 직접 확인",
            "추가 피해 방지와 신고 방법"
        ]

        prompts = [
            "concerned Korean adult holding a smartphone",
            "person examining an unexpected phone notification",
            "person contacting official customer support",
            "person organizing documents beside a telephone"
        ]

    elif category == "생활비 절약":
        points = [
            "현재 사용 상황과 비용 확인",
            "실천 가능한 절약 방법",
            "변경 전후 비용과 주의사항 확인"
        ]

        prompts = [
            "Korean household desk with bills and calculator",
            "person reviewing household expenses",
            "person managing everyday household resources",
            "organized expense notebook beside calculator"
        ]

    else:
        points = [
            "기능과 이용 조건 확인",
            "기본 사용 방법과 활용 사례",
            "주의사항 및 공식 도움말 확인"
        ]

        prompts = [
            "modern smartphone and laptop on a tidy desk",
            "person preparing to use a digital device",
            "person working with a laptop at home",
            "person reviewing information in a notebook"
        ]

    return [
        category,
        title,
        *points,
        ";".join(prompts)
    ]


def generate_content(category, title):
    prompt = (
        f"게시글 제목: {title}\n"
        f"카테고리: {category}\n"
        "제목은 변경하지 않는다.\n"
        "제목에 맞는 구체적인 핵심 내용 3개를 작성한다.\n"
        "핵심 내용은 각각 8~45자의 자연스러운 한국어.\n"
        "불필요한 외국어와 장황한 설명은 금지한다.\n"
        "확인되지 않은 기능이나 수치, 가격은 만들지 않는다.\n"
        "보이스피싱은 예방과 피해자 보호 중심으로 작성한다.\n"
        "영어 실사 사진 설명 4개를 작성한다.\n"
        "각 사진은 서로 다른 구도와 장면이어야 한다.\n"
        "대표 사진과 핵심 내용별 사진을 구성한다.\n"
        "가짜 앱 화면, 로고, 글자, 텍스트 카드 금지.\n"
        "다음 7줄 형식만 출력한다.\n"
        "P1: 첫 번째 핵심 내용\n"
        "P2: 두 번째 핵심 내용\n"
        "P3: 세 번째 핵심 내용\n"
        "IMG1: English cover photo description\n"
        "IMG2: English first point photo description\n"
        "IMG3: English second point photo description\n"
        "IMG4: English third point photo description"
    )

    for attempt in range(2):
        try:
            fields = parse_fields(call_ai(prompt))

            points = [
                fields[key]
                for key in ("P1", "P2", "P3")
            ]

            prompts = [
                fields[key].replace(";", ",")
                for key in (
                    "IMG1", "IMG2", "IMG3", "IMG4"
                )
            ]

            if not all(
                8 <= len(p) <= 65 and clean_korean(p)
                for p in points
            ):
                raise ValueError("Invalid Korean points")

            if len(set(points)) != 3:
                raise ValueError("Duplicate points")

            if not all(
                len(p) >= 15
                and re.search(r"[a-zA-Z]", p)
                and not re.search(r"[가-힣]", p)
                for p in prompts
            ):
                raise ValueError("Invalid image prompts")

            if len(set(prompts)) != 4:
                raise ValueError("Duplicate image prompts")

            return [
                category,
                title,
                *points,
                ";".join(prompts)
            ]

        except Exception as error:
            print(
                "Content attempt failed:",
                str(error)[:150]
            )
            time.sleep(2)

    print("Using reserve content:", title)

    return fallback_content(category, title)


def generate_topics(day):
    folder = Path("daily") / day.isoformat()
    folder.mkdir(parents=True, exist_ok=True)

    cache = folder / "topics.json"

    if cache.exists():
        rows = json.loads(
            cache.read_text(encoding="utf-8")
        )

        if len(rows) != 3:
            raise RuntimeError("Invalid cached topics")

        if not all(len(row) == 6 for row in rows):
            raise RuntimeError("Invalid cached structure")

        print("Using saved topic plan")
        return rows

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

    rows = []

    for category in categories:
        title = select_title(
            category, history, day
        )

        row = generate_content(
            category, title
        )

        rows.append(row)
        history.append(title)

        print("Selected:", category, title)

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

    print("AI TOPIC PLAN SUCCESS")

    return rows
