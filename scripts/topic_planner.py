import os
import re
import json
import time
import requests
import unicodedata

from pathlib import Path
from difflib import SequenceMatcher

MODEL = "@cf/meta/llama-3.1-8b-instruct"

CATEGORIES = [
    "AI 활용법",
    "스마트폰 꿀팁",
    "무료 앱 추천",
    "생활비 절약",
    "무자본 부업",
    "AI 프로젝트"
]

EXISTING_TOPICS = """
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

FALLBACK = [
    [
        "스마트폰 꿀팁",
        "갤럭시 모드 및 루틴 활용 방법",
        "자동 실행 조건 설정",
        "생활 패턴별 루틴 활용",
        "자동 실행 결과 확인",
        "smartphone beside a morning alarm clock;"
        "person organizing a daily routine;"
        "smartphone beside bedside lamp;"
        "person reviewing daily habits"
    ],
    [
        "무료 앱 추천",
        "구글 포토 사진 검색 활용법",
        "사진 검색 기능",
        "인물과 장소별 정리",
        "사진 개인정보 관리",
        "smartphone beside printed family photographs;"
        "person searching through photo albums;"
        "organized travel photographs on a desk;"
        "person protecting private photographs"
    ],
    [
        "생활비 절약",
        "냉장고 전기 사용량 줄이는 방법",
        "냉장고 온도 관리",
        "식재료 보관 공간 정리",
        "문 여는 횟수 줄이기",
        "modern refrigerator in a Korean kitchen;"
        "person checking refrigerator temperature;"
        "organized fresh food inside refrigerator;"
        "person closing refrigerator door"
    ],
    [
        "AI 활용법",
        "챗GPT 면접 준비 활용 방법",
        "예상 질문 정리",
        "모의 면접 연습",
        "답변 개선 및 검토",
        "professional interview preparation desk;"
        "person writing interview questions;"
        "job applicant practicing an interview;"
        "person reviewing handwritten notes"
    ],
    [
        "보이스피싱",
        "해외 결제 승인 사칭 문자 예방법",
        "신청하지 않은 결제 확인",
        "공식 카드사 앱에서 조회",
        "의심 문자 신고",
        "bank card beside smartphone on desk;"
        "concerned customer checking a payment;"
        "person contacting official card support;"
        "person reporting suspicious mobile messages"
    ],
    [
        "보이스피싱",
        "정부 지원금 사칭 문자 주의사항",
        "지원금 안내 출처 확인",
        "공식 정부 서비스 조회",
        "개인정보 요구 거절",
        "smartphone beside public service documents;"
        "person checking an official notice;"
        "citizen researching public services;"
        "person protecting personal documents"
    ],
    [
        "보이스피싱",
        "중고거래 안전결제 사칭 피해 예방법",
        "외부 결제 링크 주의",
        "공식 거래 서비스 확인",
        "의심 거래 중단",
        "secondhand goods beside smartphone;"
        "buyer examining a suspicious notification;"
        "person checking marketplace information;"
        "customer refusing a suspicious payment"
    ]
]


def normalize(text):
    text = unicodedata.normalize("NFKC", text)
    return re.sub(r"[\W_]+", "", text.lower())


def is_duplicate(title, history):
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
        ).ratio() >= 0.72:
            return True

    return False


def load_history():
    history = list(EXISTING_TOPICS)

    for path in sorted(
        Path("daily").glob("*/plan.json")
    ):
        try:
            data = json.loads(
                path.read_text(encoding="utf-8")
            )

            for post in data.get("posts", {}).values():
                title = post.get("title", "").strip()

                if title:
                    history.append(title)

        except Exception as error:
            print("History read warning:", path, error)

    for path in sorted(
        Path("daily").glob("*/topics.json")
    ):
        try:
            rows = json.loads(
                path.read_text(encoding="utf-8")
            )

            for row in rows:
                if len(row) == 6:
                    history.append(row[1])

        except Exception as error:
            print("Topic history warning:", error)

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
                        "You are a Korean blog planner. "
                        "Follow the requested line format. "
                        "Do not return JSON or Markdown."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 700,
            "temperature": 0.85
        },
        timeout=90
    )

    response.raise_for_status()

    data = response.json()

    if not data.get("success"):
        raise RuntimeError("AI request failed")

    result = data["result"]

    if "choices" in result:
        return result["choices"][0]["message"]["content"]

    if "response" in result:
        return result["response"]

    raise RuntimeError("Unknown response format")


def parse_response(raw):
    fields = {}

    for line in raw.splitlines():
        line = line.strip()
        line = line.replace("**", "")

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

    required = [
        "TITLE",
        "P1",
        "P2",
        "P3",
        "IMG1",
        "IMG2",
        "IMG3",
        "IMG4"
    ]

    if not all(key in fields for key in required):
        raise ValueError("Missing required fields")

    return fields


def validate_row(row, history):
    if len(row) != 6:
        raise ValueError("Invalid row")

    category, title, p1, p2, p3, scenes = row

    if category not in CATEGORIES + ["보이스피싱"]:
        raise ValueError("Invalid category")

    if not 5 <= len(title) <= 80:
        raise ValueError("Invalid title")

    if is_duplicate(title, history):
        raise ValueError("Duplicate topic: " + title)

    for value in [title, p1, p2, p3]:
        if not re.search(r"[가-힣]", value):
            raise ValueError("Korean text required")

    prompts = scenes.split(";")

    if len(prompts) != 4:
        raise ValueError("Four image prompts required")

    for prompt in prompts:
        if not re.search(r"[a-zA-Z]", prompt):
            raise ValueError("English prompt required")

    if len(set(prompts)) != 4:
        raise ValueError("Duplicate image prompts")

    return row


def generate_one(category, history, day):
    rejected = []

    for attempt in range(2):
        prompt = (
            f"날짜: {day.isoformat()}\n"
            f"카테고리: {category}\n"
            "한국 티스토리 생활정보 블로그에 "
            "새로운 게시글 주제 하나를 선정하라.\n"
            "기존 제목의 단순 변형은 금지한다.\n"
            "기존 주제와 내용이 다른 주제를 선택하라.\n"
            "제목과 핵심 내용은 한국어로 작성한다.\n"
            "이미지 설명은 영어 실사 사진으로 작성한다.\n"
            "텍스트 카드, 로고, 가짜 앱 화면은 금지한다.\n"
            "사진마다 다른 장면을 사용한다.\n"
            "보이스피싱은 예방과 피해자 보호 중심이다.\n"
            "범죄 실행 방법이나 사기 대본은 금지한다.\n"
            "수익 보장 및 검증되지 않은 통계 금지.\n"
            "아래 8줄 형식만 사용한다.\n"
            "TITLE: 한국어 제목\n"
            "P1: 첫 번째 핵심 내용\n"
            "P2: 두 번째 핵심 내용\n"
            "P3: 세 번째 핵심 내용\n"
            "IMG1: English cover photo description\n"
            "IMG2: English photo for first point\n"
            "IMG3: English photo for second point\n"
            "IMG4: English photo for third point\n"
            "기존 주제 목록:\n"
            + "\n".join(history[-100:])
            + "\n이전 실패 내용:\n"
            + "\n".join(rejected)
        )

        try:
            raw = call_ai(prompt)
            fields = parse_response(raw)

            scenes = ";".join(
                fields[key].replace(";", ",")
                for key in [
                    "IMG1",
                    "IMG2",
                    "IMG3",
                    "IMG4"
                ]
            )

            row = [
                category,
                fields["TITLE"],
                fields["P1"],
                fields["P2"],
                fields["P3"],
                scenes
            ]

            validate_row(row, history)

            print("AI topic selected:", row[1])

            return row

        except Exception as error:
            message = str(error)[:200]
            rejected.append(message)

            print(
                "Topic attempt",
                attempt + 1,
                "failed:",
                message
            )

            time.sleep(2)

    print("Trying reserve topic")

    for row in FALLBACK:
        if row[0] != category:
            continue

        if is_duplicate(row[1], history):
            continue

        validate_row(row, history)

        print("Reserve topic selected:", row[1])

        return list(row)

    if category != "보이스피싱":
        for row in FALLBACK:
            if row[0] == "보이스피싱":
                continue

            if is_duplicate(row[1], history):
                continue

            validate_row(row, history)

            print("Reserve topic selected:", row[1])

            return list(row)

    raise RuntimeError(
        "No unused topic available for " + category
    )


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
        "생활비 절약",
        "AI 활용법",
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
        row = generate_one(
            category,
            history,
            day
        )

        rows.append(row)
        history.append(row[1])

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

    for row in rows:
        print(row[0], ":", row[1])

    return rows
