# 테스트 공통 설정
# jetson/ 와 pi/ 는 각각 다른 보드에 배포되는 독립 폴더라 패키지가 아니다.
# 두 폴더를 import 경로에 추가하고, torch/YOLO/Google STT 가 필요 없는 순수 모듈만 테스트한다.
# (두 폴더 모두 config.py 가 있어 이름이 겹치므로, 테스트에서 `import config` 는 쓰지 않는다)
import importlib.util
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for sub in ("jetson", "pi"):
    sys.path.insert(0, os.path.join(ROOT, sub))


def load_module(rel_path, name):
    """경로로 모듈을 불러온다 (이름이 겹치는 config.py 용)"""
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, rel_path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
