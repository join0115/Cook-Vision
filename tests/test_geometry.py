import math

import pytest

from geometry import angle_to_clock, clock_direction, relative_angle

HAND = (100.0, 100.0)


# ── 이미지 좌표 → 시계 방향 (y 는 아래로 증가) ─────────────

@pytest.mark.parametrize("target, hour", [
    ((100, 0), 12),    # 위
    ((200, 100), 3),   # 오른쪽
    ((100, 200), 6),   # 아래
    ((0, 100), 9),     # 왼쪽
    ((200, 0), 2),     # 오른쪽 위 45° → 1시와 2시 경계(45°)는 2시
    ((0, 200), 8),     # 왼쪽 아래 225° → 8시
])
def test_clock_direction_cardinal_and_diagonal(target, hour):
    assert clock_direction(HAND, target) == hour


def test_regression_not_rotated_180_degrees():
    """원본 공식 atan2(dy, dx) - 90 은 위쪽 재료를 6시, 오른쪽 재료를 9시로 안내했다."""
    def original(hand, obj):
        a = math.degrees(math.atan2(obj[1] - hand[1], obj[0] - hand[0])) - 90
        return angle_to_clock(a + 360 if a < 0 else a)

    above = (100, 0)
    assert original(HAND, above) == 6          # 원본: 틀림
    assert clock_direction(HAND, above) == 12  # 수정: 맞음


@pytest.mark.parametrize("hour", range(1, 13))
def test_every_hour_reachable(hour):
    """1~12시 모두 나올 수 있어야 한다 (각 시의 정중앙 방향)"""
    rad = math.radians(hour * 30)
    target = (HAND[0] + 100 * math.sin(rad), HAND[1] - 100 * math.cos(rad))
    assert clock_direction(HAND, target) == hour


# ── 각도 → 시 경계값 ───────────────────────────────

@pytest.mark.parametrize("angle, hour", [
    (0, 12), (14.99, 12), (15, 1), (44.99, 1), (45, 2),
    (344.99, 11), (345, 12), (359.99, 12), (360, 12), (-10, 12), (720 + 90, 3),
])
def test_angle_to_clock_boundaries(angle, hour):
    """12시 구간(345°~15°)이 0°를 걸쳐 있어도 정확해야 한다 — 원본의 체이닝 비교 버그 회귀 방지"""
    assert angle_to_clock(angle) == hour


def test_relative_angle_range():
    for target in [(100, 0), (200, 100), (100, 200), (0, 100), (99.9, 0)]:
        assert 0 <= relative_angle(HAND, target) < 360


def test_same_position_does_not_crash():
    assert clock_direction(HAND, HAND) == 12
