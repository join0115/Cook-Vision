import socket

import pytest

from client_protocol import SPOKEN_TO_INGREDIENT, match_ingredient, parse_response
from conftest import load_module
from server_protocol import encode_error, encode_found, encode_not_found, normalize_ingredient

JETSON_CLASS_NAMES = load_module("jetson/config.py", "jetson_config").CLASS_NAMES
INGREDIENT_CLASSES = set(JETSON_CLASS_NAMES) - {"hand"}


# ── 재료 이름: Pi 가 보내는 이름 ↔ YOLO 클래스 ─────────────

@pytest.mark.parametrize("spoken", sorted(SPOKEN_TO_INGREDIENT))
def test_every_spoken_ingredient_is_a_model_class(spoken):
    """원본은 'Egg'/'FriedEgg' 를 보내 모델 클래스 'eggs'/'friedeggs' 와 절대 일치하지 않았다."""
    assert SPOKEN_TO_INGREDIENT[spoken].class_name in INGREDIENT_CLASSES


def test_every_model_ingredient_can_be_requested():
    requestable = {ing.class_name for ing in SPOKEN_TO_INGREDIENT.values()}
    assert requestable == INGREDIENT_CLASSES


@pytest.mark.parametrize("received, expected", [
    ("Egg", "eggs"), ("FriedEgg", "friedeggs"), ("fried egg", "friedeggs"),
    ("eggs", "eggs"), ("Bread", "bread"), ("  tomato \n", "tomato"),
])
def test_server_normalizes_old_and_new_names(received, expected):
    """옛 클라이언트(Egg/FriedEgg)가 보내도 서버가 맞게 해석한다"""
    assert normalize_ingredient(received) == expected


@pytest.mark.parametrize("transcript, class_name", [
    ("bread", "bread"),
    ("Where is the bread?", "bread"),
    ("fried egg", "friedeggs"),             # 'egg' 보다 'fried egg' 를 먼저 찾아야 함
    ("where are the fried eggs", "friedeggs"),
    ("Egg.", "eggs"),
    ("TOMATOES", "tomato"),
])
def test_match_ingredient_from_speech(transcript, class_name):
    assert match_ingredient(transcript).class_name == class_name


@pytest.mark.parametrize("transcript", [None, "", "where is the pizza", "eggplant"])
def test_match_ingredient_unknown(transcript):
    assert match_ingredient(transcript) is None


# ── 응답 형식: 서버 encode ↔ 클라이언트 parse ──────────────

@pytest.mark.parametrize("direction", range(1, 13))
def test_found_round_trip(direction):
    r = parse_response(encode_found(direction).decode("utf-8"))
    assert r.found is True and r.direction == direction


def test_not_found_round_trip():
    r = parse_response(encode_not_found().decode("utf-8"))
    assert r.found is False and r.direction is None


def test_error_round_trip():
    r = parse_response(encode_error("frame").decode("utf-8"))
    assert r.found is False and r.error == "frame"


@pytest.mark.parametrize("bad", [0, 13, -1])
def test_encode_rejects_invalid_direction(bad):
    with pytest.raises(ValueError):
        encode_found(bad)


@pytest.mark.parametrize("line", ["재료 있음3", "있음|13", "hello"])
def test_parse_rejects_garbage(line):
    with pytest.raises(ValueError):
        parse_response(line)


def test_back_to_back_messages_over_real_socket():
    """원본은 '재료 있음' 과 '3' 을 따로 보내고 recv() 로 따로 받았다.
    TCP 는 경계를 보장하지 않아 둘이 붙어 올 수 있었다.
    → 응답이 연달아 도착해도 줄 단위로 정확히 나눠 읽히는지 실제 소켓으로 확인."""
    server, client = socket.socketpair()
    try:
        server.sendall(encode_found(3) + encode_not_found() + encode_found(12))
        reader = client.makefile("r", encoding="utf-8")
        got = [parse_response(reader.readline()) for _ in range(3)]
    finally:
        server.close()
        client.close()
    assert [(r.found, r.direction) for r in got] == [(True, 3), (False, None), (True, 12)]
