"""저장소에 포함된 에셋이 코드가 기대하는 대로 다 있는지 확인"""
import os

import pytest

from conftest import ROOT

VOICE = os.path.join(ROOT, "assets", "voice")


@pytest.mark.parametrize("hour", range(1, 13))
def test_clock_voice_exists_for_every_direction(hour):
    """geometry.clock_direction 이 돌려줄 수 있는 1~12시 모두 안내 음성이 있어야 한다"""
    assert os.path.isfile(os.path.join(VOICE, "clock", f"{hour}.wav"))


@pytest.mark.parametrize("name", [
    "cooking_assist_glasses.step", "cooking_assist_glasses.stl", "cooking_assist_glasses.f3d",
])
def test_3d_model_files_exist(name):
    assert os.path.isfile(os.path.join(ROOT, "assets", "3d-model", name))
