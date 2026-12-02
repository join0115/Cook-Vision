"""
재료 위치 안내 서버 (젯슨나노)

라즈베리파이(pi/ingredient_locator_client.py)로부터 소켓으로 재료 이름을 받으면,
카메라 스트림 한 프레임에 대해 YOLOv5로 손(hand)과 재료를 탐지하고,
손을 기준으로 재료가 몇 시 방향에 있는지 계산해서 응답한다.

원본: 베트남 코드/JetDo.py
정리하며 수정한 부분:
  - 하드코딩된 스트림 URL/모델 경로/소켓 host를 config.py(환경변수)로 이동
  - 12시 방향 판정 버그 수정: `if 345 <= angle < 15`는 파이썬 체이닝 비교라서
    (345 <= angle) and (angle < 15)로 해석되어 항상 False였다.
  - 방향 180° 회전 버그 수정 (위쪽 재료를 6시로 안내) → 계산을 geometry.py로 분리
  - 계란/계란후라이 이름 불일치 수정 (Egg ↔ eggs) → server_protocol.normalize_ingredient
  - 응답을 두 번 나눠 보내 받는 쪽에서 붙어버릴 수 있던 문제 → 한 줄 응답(server_protocol)
  - 클라이언트 1개만 처리하고 끝나던 구조는 원본 동작을 그대로 보존
    (재연결 루프 추가는 기능 확장이라 이번 정리 범위에서 제외, docs/KNOWN_ISSUES.md에 기록)
"""

import socket
import sys

import cv2
import numpy as np
import torch

from config import CAMERA_STREAM_URL, CLASS_NAMES, MODEL_WEIGHTS_PATH, SOCKET_HOST, SOCKET_PORT, YOLOV5_REPO_PATH
from geometry import clock_direction
from server_protocol import encode_error, encode_found, encode_not_found, normalize_ingredient

sys.path.insert(0, YOLOV5_REPO_PATH)
from models.experimental import attempt_load  # noqa: E402
from utils.datasets import letterbox  # noqa: E402
from utils.general import non_max_suppression, scale_coords  # noqa: E402


def main() -> None:
    cap = cv2.VideoCapture(CAMERA_STREAM_URL)
    if not cap.isOpened():
        print("Error: Unable to open video stream.")
        sys.exit(1)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = attempt_load(MODEL_WEIGHTS_PATH, map_location=device)
    model.to(device)
    model.eval()

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:
        server_socket.bind((SOCKET_HOST, SOCKET_PORT))
        server_socket.listen()
        print(f"서버가 {SOCKET_HOST}:{SOCKET_PORT}에서 실행 중입니다.")

        conn, addr = server_socket.accept()
        print(f"{addr}에서 연결되었습니다.")

        while True:
            ingredient_data = conn.recv(1024).decode().strip()
            if not ingredient_data:
                break
            ingredient_data = normalize_ingredient(ingredient_data)
            print(f"확인할 재료: {ingredient_data}")

            ret, frame = cap.read()
            if not ret:
                conn.sendall(encode_error("frame"))
                continue

            img = letterbox(frame, new_shape=320)[0]
            img = img[:, :, ::-1].transpose(2, 0, 1)
            img = np.ascontiguousarray(img)

            img = torch.from_numpy(img).to(device)
            img = img.float()
            img /= 255.0
            if img.ndimension() == 3:
                img = img.unsqueeze(0)

            with torch.no_grad():
                pred = model(img, augment=False)[0]
            pred = non_max_suppression(pred, 0.5, 0.45, classes=None, agnostic=False)

            hand_position = None
            other_objects = []

            for det in pred:
                if len(det):
                    det[:, :4] = scale_coords(img.shape[2:], det[:, :4], frame.shape).round()
                    for *xyxy, conf, cls in reversed(det):
                        label = CLASS_NAMES[int(cls)].lower()
                        center_x, center_y = float(xyxy[0] + xyxy[2]) / 2, float(xyxy[1] + xyxy[3]) / 2
                        if label == "hand":
                            hand_position = (center_x, center_y)
                        elif label == ingredient_data:
                            other_objects.append((label, center_x, center_y))

            if hand_position and other_objects:
                obj_name, obj_x, obj_y = other_objects[0]
                direction = clock_direction(hand_position, (obj_x, obj_y))
                print(f"{obj_name}는 Hand의 {direction}시 방향에 있습니다.")
                conn.sendall(encode_found(direction))   # 한 줄로 한 번에 전송
            else:
                conn.sendall(encode_not_found())

    cap.release()


if __name__ == "__main__":
    main()
