"""
젯슨 → 라즈베리파이 응답 형식 (순수 함수)

원본은 "재료 있음" 과 "3" 을 sendall 두 번으로 따로 보냈다. TCP 는 메시지 경계를
보장하지 않기 때문에 받는 쪽 recv(1024) 에 "재료 있음3" 처럼 한 덩어리로 붙어 올 수 있었다.
→ 응답을 '한 줄(\\n 으로 끝남)'로 묶어 한 번에 보내고, 받는 쪽은 줄 단위로 읽는다.

형식
  재료 있음 : "있음|<1~12>\\n"
  재료 없음 : "없음\\n"
  처리 오류 : "오류|<메시지>\\n"

pi/client_protocol.py 의 parse_response() 가 이 형식을 해석한다 (tests 에서 왕복 검증).
"""

FOUND = "있음"
NOT_FOUND = "없음"
ERROR = "오류"
SEP = "|"

# 라즈베리파이가 보내는 이름(대소문자·옛 표기 포함) → YOLO 모델 클래스 이름
# 원본 클라이언트는 "Egg"/"FriedEgg" 를 보냈는데 모델 클래스는 "eggs"/"friedeggs" 라
# 계란·계란후라이는 절대 찾을 수 없었다.
_ALIASES = {
    "egg": "eggs",
    "friedegg": "friedeggs",
    "fried egg": "friedeggs",
    "fried eggs": "friedeggs",
}


def normalize_ingredient(name: str) -> str:
    """요청 받은 재료 이름을 모델 클래스 이름으로 맞춘다."""
    key = name.strip().lower()
    return _ALIASES.get(key, key)


def encode_found(direction: int) -> bytes:
    if not 1 <= direction <= 12:
        raise ValueError(f"방향은 1~12 사이여야 합니다: {direction}")
    return f"{FOUND}{SEP}{direction}\n".encode("utf-8")


def encode_not_found() -> bytes:
    return f"{NOT_FOUND}\n".encode("utf-8")


def encode_error(message: str) -> bytes:
    return f"{ERROR}{SEP}{message}\n".encode("utf-8")
