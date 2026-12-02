"""
라즈베리파이 쪽 통신 규칙 (순수 함수)

- 음성 인식 결과 → 젯슨에 보낼 재료 이름(= YOLO 모델 클래스 이름)
- 젯슨 응답 한 줄 → (재료 있음 여부, 방향) 해석

응답 형식은 jetson/server_protocol.py 참고. 두 보드가 따로 배포되기 때문에
같은 규칙을 양쪽에 두고, tests 에서 서로 맞는지 왕복 검증한다.
"""

from typing import NamedTuple, Optional

FOUND = "있음"
NOT_FOUND = "없음"
ERROR = "오류"
SEP = "|"


class Ingredient(NamedTuple):
    class_name: str   # 젯슨에 보내는 이름 = YOLO 클래스 이름
    voice_name: str   # assets/voice 안내 음성 파일 이름 (원본 표기 유지, KNOWN_ISSUES 참고)


# 음성 인식(영어) 결과 → 재료
SPOKEN_TO_INGREDIENT = {
    "bread":     Ingredient("bread", "Bread"),
    "cheese":    Ingredient("cheese", "Cheese"),
    "ham":       Ingredient("ham", "Ham"),
    "egg":       Ingredient("eggs", "Egg"),
    "eggs":      Ingredient("eggs", "Egg"),
    "fried egg": Ingredient("friedeggs", "FriedEgg"),
    "fried eggs": Ingredient("friedeggs", "FriedEgg"),
    "lettuce":   Ingredient("lettuce", "Lettuce"),
    "tomato":    Ingredient("tomato", "Tomato"),
    "tomatoes":  Ingredient("tomato", "Tomato"),
}


def match_ingredient(transcript: Optional[str]) -> Optional[Ingredient]:
    """STT 결과 문장에서 재료를 찾는다. 'Where is the bread?' 처럼 문장이어도 된다.
    여러 단어짜리(fried egg)를 먼저 확인해서 'egg' 로 잘못 잡히지 않게 한다."""
    if not transcript:
        return None
    text = " " + " ".join(transcript.lower().replace("?", " ").replace(".", " ").split()) + " "
    for spoken in sorted(SPOKEN_TO_INGREDIENT, key=len, reverse=True):
        if f" {spoken} " in text:
            return SPOKEN_TO_INGREDIENT[spoken]
    return None


class Response(NamedTuple):
    found: bool
    direction: Optional[int] = None
    error: Optional[str] = None


def parse_response(line: str) -> Response:
    """젯슨 응답 한 줄을 해석한다."""
    line = line.strip()
    head, _, rest = line.partition(SEP)
    if head == FOUND:
        direction = int(rest)
        if not 1 <= direction <= 12:
            raise ValueError(f"잘못된 방향: {rest}")
        return Response(True, direction)
    if head == NOT_FOUND:
        return Response(False)
    if head == ERROR:
        return Response(False, error=rest)
    raise ValueError(f"알 수 없는 응답: {line!r}")
