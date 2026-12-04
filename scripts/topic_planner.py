import os
import re
import json
import time
import unicodedata
import requests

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

EXISTING_TOPICS = [
    "챗GPT 무료 활용법",
    "갤럭시 저장공간 관리",
    "QR 다국어 메뉴판",
    "스마트폰 문서 스캔",
    "정기결제 해지",
    "스팸 문자 차단",
    "구글 렌즈",
    "어카운트인포",
    "갤럭시 분실 기기 찾기",
    "챗GPT 가계부",
    "갤럭시 배터리 절약",
    "겨울철 난방비 절약",
    "갤럭시 데이터 절약",
    "구글 킵 메모 활용법",
    "챗GPT 여행 계획",
    "전기요금 사용량 확인",
    "갤럭시 사진 자동 백업",
    "챗GPT 이메일 작성",
    "구글 캘린더 일정 관리",
    "통신비 절약",
    "갤럭시 앱 권한 관리",
    "챗GPT 영어 공부",
    "갤럭시 보안 업데이트",
    "자동차 주유비 절약",
    "구글 드라이브 파일 정리",
    "챗GPT 냉장고 식재료 요리",
    "갤럭시 긴급 연락처 설정",
    "외식비 식비 관리",
    "검찰 경찰 사칭",
    "저금리 대환대출 사기",
    "가족 사칭 문자",
    "택배 스미싱",
    "카드 발급 사칭",
    "부고 청첩장 스미싱",
    "악성 앱 설치 유도",
    "AI 음성 가족 사칭",
    "투자 리딩방 사기",
    "송금 피해 즉시 대처"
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

        similarity = SequenceMatcher(
            None, current, previous
        ).ratio()

        if similarity >= 0.72:
            return True

    return False


def load_history():
    history = list(EXISTING_TOPICS)

    for path in sorted(Path("daily").glob("*/plan.json")):
        data = json.loads(
            path.read_text(encoding="utf-8")
        )

        for post in data.get("posts", {}).values():
            title = post.get("title", "").strip()

            if title:
                history.append(title)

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
                        "You are a Korean blog topic planner. "
                        "Return only valid JSON. "
                        "Do not use Markdown."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 2000,
            "temperature": 0.7
        },
        timeout=90
    )

    response.raise_for_status()

    data = response.json()

    if not data.get("success"):
        raise RuntimeError("Cloudflare AI request failed")

    result = data["result"]

    if "choices" in result:
        return result["choices"][0]["message"]["content"]

    if "response" in result:
        return result["response"]

    raise RuntimeError("Unknown AI response format")


def parse_json(text):
    start = text.find("{")
    end = text.rfind("}")

    if start < 0 or end < start:
        raise ValueError("JSON not found")

    return json.loads(text[start:end + 1])


def validate(data, history):
    if not isinstance(data, dict):
        raise ValueError("Invalid JSON structure")

    rows = []
    used = list(history)

    for slot in ("a", "b", "voice"):
        post = data[slot]

        title = post["title"].strip()
        category = post["category"].strip()
        points = post["points"]
        prompts = post["prompts"]

        if not 5 <= len(title) <= 80:
            raise ValueError("Invalid title length")

        if is_duplicate(title, used):
            raise ValueError("Duplicate topic: " + title)

        if slot == "voice":
            category = "보이스피싱"
        elif category not in CATEGORIES:
            raise ValueError("Invalid category")

        if not isinstance(points, list) or len(points) != 3:
            raise ValueError("Three points required")

        if not isinstance(prompts, list) or len(prompts) != 4:
            raise ValueError("Four image prompts required")

        if not all(
            isinstance(p, str) and p.strip()
            for p in points + prompts
        ):
            raise ValueError("Empty or invalid text")

        if not all(
            re.search(r"[가-힣]", p)
            for p in [title] + points
        ):
            raise ValueError("Korean text required")

        if not all(
            re.search(r"[a-zA-Z]", p)
            for p in prompts
        ):
            raise ValueError("English image prompts required")

        rows.append([
            category,
            title,
            points[0],
            points[1],
            points[2],
            ";".join(
                p.replace(";", ",").strip()
                for p in prompts
            )
        ])

        used.append(title)

    return rows


def generate_topics(day):
    folder = Path("daily") / day.isoformat()
    folder.mkdir(parents=True, exist_ok=True)

    cache = folder / "topics.json"

    if cache.exists():
        print("Using saved topic plan")
        return json.loads(
            cache.read_text(encoding="utf-8")
        )

    history = load_history()

    schema = {
        slot: {
            "title": "한국어 게시글 제목",
            "category": (
                "보이스피싱"
                if slot == "voice"
                else "스마트폰 꿀팁"
            ),
            "points": [
                "핵심 내용 1",
                "핵심 내용 2",
                "핵심 내용 3"
            ],
            "prompts": [
                "English cover photo prompt",
                "English body photo prompt 1",
                "English body photo prompt 2",
                "English body photo prompt 3"
            ]
        }
        for slot in ("a", "b", "voice")
    }

    prompt = (
        f"날짜: {day.isoformat()}\n"
        "한국 티스토리 블로그 스마트한 하루의 "
        "새로운 게시글 주제 3개를 선정하라.\n"
        "a와 b는 서로 다른 생활정보 분야로 선정한다.\n"
        "voice는 보이스피싱 예방 및 피해자 보호 주제다.\n"
        "범죄 실행 방법이나 사기 대본은 금지한다.\n"
        "실용적이고 구체적인 검색형 제목을 작성한다.\n"
        "검증되지 않은 통계나 수익 보장은 금지한다.\n"
        "기존 주제와 의미가 유사한 주제도 제외한다.\n"
        "사진 프롬프트는 영어로 작성한다.\n"
        "실사 사진, 자연스러운 인물과 사물 중심.\n"
        "텍스트 카드, 가짜 앱 화면, 로고는 금지한다.\n"
        "각 글에 서로 다른 사진 장면 4개를 작성한다.\n"
        "첫 사진은 대표 이미지이며 나머지는 "
        "핵심 내용 3개와 각각 대응해야 한다.\n"
        "허용 카테고리: "
        + ", ".join(CATEGORIES)
        + "\n기존 주제 목록:\n"
        + json.dumps(history, ensure_ascii=False)
        + "\n다음 JSON 구조로만 응답하라:\n"
        + json.dumps(schema, ensure_ascii=False)
    )

    last_error = None

    for attempt in range(3):
        try:
            raw = call_ai(prompt)
            data = parse_json(raw)
            rows = validate(data, history)

            temp = cache.with_suffix(".tmp")

            temp.write_text(
                json.dumps(
                    rows,
                    ensure_ascii=False,
                    indent=2
                ),
                encoding="utf-8"
            )

            temp.replace(cache)

            print("AI TOPIC PLAN SUCCESS")

            for row in rows:
                print(row[0], ":", row[1])

            return rows

        except Exception as error:
            last_error = error

            print(
                "Topic attempt",
                attempt + 1,
                "failed:",
                str(error)[:200]
            )

            prompt += (
                "\n이전 응답 오류를 수정하라: "
                + str(error)[:200]
            )

            if attempt < 2:
                time.sleep(3)

    raise RuntimeError(
        "Topic generation failed: " + str(last_error)
    )
