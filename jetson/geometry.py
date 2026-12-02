"""
손 기준 재료 방향 계산 (순수 함수 — torch/YOLO 없이 테스트 가능)

ingredient_locator_server.py 와 location_detector.py 에 똑같이 복사돼 있던
각도 → 시계 방향 변환을 이 파일 하나로 모았다.

좌표계: 이미지 좌표 (x 는 오른쪽으로 증가, y 는 **아래쪽으로** 증가)
방향 규칙: 화면 위쪽 = 12시, 오른쪽 = 3시, 아래쪽 = 6시, 왼쪽 = 9시 (시계 방향)

정리하며 고친 버그 (docs/KNOWN_ISSUES.md 참고)
  1. 12시 판정 체이닝 비교 버그 — `345 <= angle < 15` 는 항상 False
  2. 방향 180° 회전 버그 — 원본 공식 `atan2(dy, dx) - 90` 은 이미지 y축이 아래로
     증가한다는 점을 반영하지 못해, 위쪽 재료를 6시·오른쪽 재료를 9시로 안내했다.
"""

import math
from typing import Tuple

Point = Tuple[float, float]


def relative_angle(hand: Point, target: Point) -> float:
    """손에서 재료를 바라본 각도. 0° = 화면 위쪽, 시계 방향으로 증가 (0 이상 360 미만)."""
    dx = target[0] - hand[0]
    dy = target[1] - hand[1]
    if dx == 0 and dy == 0:
        return 0.0   # 같은 위치: 방향이 없으므로 정면(12시)으로 둔다 (-0.0 때문에 180°가 나오는 것 방지)
    # 이미지에서 '위쪽'은 dy < 0 이므로 -dy 를 기준축으로 둔다
    return math.degrees(math.atan2(dx, -dy)) % 360.0


def angle_to_clock(angle: float) -> int:
    """각도(0=12시, 시계 방향)를 1~12시로 변환. 각 시는 ±15° 범위를 담당한다."""
    hour = int(((angle % 360.0) + 15.0) // 30.0) % 12
    return 12 if hour == 0 else hour


def clock_direction(hand: Point, target: Point) -> int:
    """손 기준 재료가 몇 시 방향인지 (1~12)"""
    return angle_to_clock(relative_angle(hand, target))
