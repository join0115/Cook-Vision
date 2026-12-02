# 👓 Cook Vision — 시각장애인용 요리 보조 안경

> 안경 카메라 + YOLOv5로 조리대 위 재료를 찾아 **"손 기준 몇 시 방향"** 으로 음성 안내하는 웨어러블

[![CI](https://github.com/join0115/Cook-Vision/actions/workflows/ci.yml/badge.svg)](https://github.com/join0115/Cook-Vision/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white)
![YOLOv5](https://img.shields.io/badge/YOLOv5-custom%20trained-111F68)
![Jetson Nano](https://img.shields.io/badge/Jetson%20Nano-76B900?logo=nvidia&logoColor=white)
![Raspberry Pi](https://img.shields.io/badge/Raspberry%20Pi-A22846?logo=raspberrypi&logoColor=white)
![Fusion 360](https://img.shields.io/badge/Fusion%20360-3D%20CAD-FF6B00?logo=autodesk&logoColor=white)
![Tests](https://img.shields.io/badge/tests-95%20passed-brightgreen?logo=pytest&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow)

<br>

## 📌 프로젝트 개요

대학교 졸업작품(캡스톤 디자인)으로 제작한 프로젝트입니다. 시각은 인간 감각 수용체의
약 70%를 차지하는 가장 중요한 감각이지만, 시각장애인은 그 정보의 부재로 스스로 요리하는
데 어려움을 겪습니다. 이에 안경에 부착한 카메라 영상을 YOLO로 분석해 조리대 위 재료를
인식하고, 사용자가 음성으로 "빵 어디 있어?"라고 물으면 손을 기준으로 몇 시 방향에 있는지
음성으로 안내함으로써, 타인의 도움 없이도 자율적으로 요리할 수 있도록 하는 것을
목표로 했습니다.

![젯슨나노에서 실시간으로 동작 중인 YOLOv5 탐지 화면](./assets/photos/live-detection-demo.png)
*실제 젯슨나노 화면에 라이브로 뜬 YOLOv5 탐지 결과입니다 — 토마토/계란/치즈를 실시간으로 인식하고 있습니다.*
![젯슨나노에서 실시간으로 동작 중인 YOLOv5 탐지 화면](./assets/photos/live-detection.png)

| 항목 | 내용 |
|---|---|
| 🎓 구분 | 대학교 졸업작품 (캡스톤 디자인) |
| 👥 팀 구성 | 4인 |
| 🙋 본인 역할 | **안경 프레임 설계·제작**(Fusion 360, 3D 프린팅), **YOLOv5 학습**, 전반적인 코드 참여 |
| 🧠 인식 대상 | hand + 재료 7종 (bread / cheese / eggs / friedeggs / ham / lettuce / tomato) |
| ✅ 테스트 | pytest **95개** · GitHub Actions 자동 검사 |

<br>

## 🏗 시스템 아키텍처

```mermaid
graph TB
    subgraph G["👓 안경 (착용)"]
        CAM["📷 카메라"]
        MIC["🎙 마이크 · 스피커<br/>ReSpeaker 2-Mics HAT"]
        PI["🍓 Raspberry Pi<br/>pi/ingredient_locator_client.py"]
    end
    subgraph J["🎒 연산 보드 (별도 휴대)"]
        JET["🟩 Jetson Nano<br/>jetson/ingredient_locator_server.py"]
        YOLO["🧠 YOLOv5 커스텀 모델<br/>손 + 재료 7종"]
        GEO["🧭 손 기준 시계 방향<br/>jetson/geometry.py"]
    end
    STT["☁️ Google Speech-to-Text"]

    CAM -->|motionEye MJPEG 스트림| JET
    MIC -->|음성| PI
    PI <-->|스트리밍 인식| STT
    PI -->|"재료 이름 (TCP)"| JET
    JET --> YOLO --> GEO
    GEO -->|"한 줄 응답: 있음, 3시"| PI
    PI -->|"사전 녹음 음성<br/>'빵은 … 3시 방향'"| MIC
    WAKE["🗣 웨이크워드 (Porcupine)<br/>experiments/"] -.->|미완성 통합| PI
```

> 실선은 각 요소가 개별적으로 동작을 확인한 흐름, 점선은 시도했지만 통합하지 못한 부분입니다.
> 자세한 내용은 [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md)에 있습니다.

<br>

## ⚙ 핵심 기능

### 1. 손·재료 탐지 — YOLOv5 커스텀 학습 (`jetson/`)
- 커스텀 데이터셋으로 **손 + 샌드위치 재료 7종**을 학습
- Jetson Nano에서 입력 320px, `conf 0.5`, `iou 0.45`로 실시간 추론

| 학습 배치 | 검증 라벨 |
|---|---|
| ![YOLO 학습 배치](./assets/photos/yolo-train-batch.jpg) | ![YOLO 검증 라벨](./assets/photos/yolo-val-batch-labels.jpg) |

### 2. 손 기준 시계 방향 안내 (`jetson/geometry.py`)
- 손 중심 → 재료 중심의 각도를 구해 **1~12시**로 변환 (각 시가 ±15° 담당)
- 이미지 좌표는 y가 아래로 증가하므로 `atan2(dx, -dy)`로 **화면 위쪽 = 12시, 오른쪽 = 3시**

| 재료 위치(손 기준) | 위 | 오른쪽 위 | 오른쪽 | 아래 | 왼쪽 |
|---|---|---|---|---|---|
| 안내 | 12시 | 1~2시 | 3시 | 6시 | 9시 |

### 3. 음성 질문 → 음성 안내 (`pi/`)
- Google STT 스트리밍으로 "Where is the **fried egg**?" 같은 문장에서 재료를 찾음
  (`fried egg`를 `egg`보다 먼저 검사해 잘못 잡히지 않게)
- 응답에 따라 **사전 녹음 음성**(재료 이름 → "~시 방향")을 순서대로 재생

### 4. 두 보드 간 통신 (`jetson/server_protocol.py` ↔ `pi/client_protocol.py`)

| 상황 | 젯슨 → 파이 (한 줄) |
|---|---|
| 재료 있음 | `있음\|3` |
| 재료 없음 | `없음` |
| 카메라 프레임 오류 | `오류\|frame` |

### 5. 안경 프레임 설계·제작 (`assets/3d-model/`) — 본인 담당
- Fusion 360으로 카메라·보드를 얹을 수 있는 안경 프레임을 설계하고 3D 프린터로 출력
- 원본(`.f3d`)과 다른 CAD에서 열 수 있는 `.step`, 출력용 `.stl` 모두 공개

| 분해도 렌더 | 등각 렌더 |
|---|---|
| ![분해도](./assets/3d-model/render-exploded-view.png) | ![등각 렌더](./assets/3d-model/render-isometric.png) |

| 3D 프린트 출력물 | | 착용 모습 |
|---|---|---|
| ![출력물 1](./assets/photos/hardware-3d-print-1.jpg) | ![출력물 2](./assets/photos/hardware-3d-print-2.jpg) | ![착용](./assets/photos/Cook_vision.png) |

<br>

## 🙋 본인 기여 상세

- ✅ **안경 프레임 설계·제작** — Fusion 360 모델링, 3D 프린팅 출력
- ✅ **YOLOv5 학습** — 손 + 재료 7종 커스텀 학습, Jetson Nano 실시간 추론
- ✅ **전반적인 코드 참여** — 젯슨 탐지·소켓 서버, 파이 음성 클라이언트
- ✅ **졸업 후 코드 재정리** — 하드웨어 고장으로 실행 환경이 사라진 뒤, 남은 사본을 분석해
  검증된 코드(`jetson/`, `pi/`)와 미완성 시도(`experiments/`)를 구분하고, 하드코딩된 API 키·IP를 제거
- ✅ **테스트 95개 + CI** — 테스트를 붙이려고 코드를 다시 읽으며 버그 3개를 새로 발견해 고쳤고, 1차 정리 때 고친 버그를 포함해 4개 모두 회귀 테스트로 고정

### 🐛 정리하며 찾아 고친 버그

| 버그 | 증상 | 수정 |
|---|---|---|
| 12시 판정 체이닝 비교 `345 <= angle < 15` | 12시 방향이 **절대** 나오지 않음 | `angle_to_clock()` 공식으로 통합 |
| 방향 공식 `atan2(dy, dx) - 90` | 위쪽 재료를 **6시**, 오른쪽을 **9시**로 안내 (180° 회전) | `atan2(dx, -dy)` |
| 재료 이름 `Egg` ↔ 모델 클래스 `eggs` | 계란·계란후라이를 **절대** 못 찾음 | 클라이언트가 클래스 이름 전송 + 서버가 옛 이름도 변환 |
| 응답을 `send` 두 번으로 나눠 전송 | TCP에서 `재료 있음3`처럼 붙어 오면 안내 꼬임 | `있음\|3\n` 한 줄 + 줄 단위 읽기 |

모두 회귀 테스트로 고정했습니다. 자세한 경위는 [docs/KNOWN_ISSUES.md](./docs/KNOWN_ISSUES.md)에 있습니다.

<br>

## ✅ 테스트 현황

```
tests/
├── test_protocol.py   # 48개 — 재료 이름↔모델 클래스 일치, 음성 문장 매칭, 응답 왕복,
│                      #         잘못된 입력 거부, 실제 소켓으로 연속 응답 분리
├── test_geometry.py   # 32개 — 상하좌우·대각선 방향, 1~12시 전부, 0°/345°/360° 경계값,
│                      #         180° 회전 버그 회귀
└── test_assets.py     # 15개 — 1~12시 안내 음성, 3D 모델 파일 존재
                       # 합계 95개
```

```bash
pip install -r requirements-dev.txt   # torch·YOLO·Google STT 없이 pytest만
pytest -v
```

실제 기기(Jetson/Pi)는 하드웨어 오류로 남아 있지 않아, 테스트는 **계산·통신 규칙**만 검증합니다.

<br>

## 🗂 디렉토리 구조

```
Cook-Vision/
├── jetson/                          # 젯슨나노: YOLO 탐지 + 소켓 서버
│   ├── ingredient_locator_server.py #   진입점 (재료 위치 응답 서버)
│   ├── location_detector.py         #   화면에 박스 + 방향 출력 (디버그 뷰어)
│   ├── ingredient_detector.py       #   재료 존재 여부 확인
│   ├── detection_viewer.py          #   탐지 화면만 보기
│   ├── geometry.py                  #   🧭 손 기준 시계 방향 계산 (순수 함수)
│   ├── server_protocol.py           #   📨 응답 형식 (순수 함수)
│   └── config.py                    #   환경변수 설정
├── pi/                              # 라즈베리파이: 음성 인식·출력 + 소켓 클라이언트
│   ├── ingredient_locator_client.py #   진입점
│   ├── client_protocol.py           #   📨 재료 매칭·응답 해석 (순수 함수)
│   └── config.py
├── experiments/                     # 시도했지만 완성 못 한 프로토타입 (파일마다 이유 명시)
├── assets/
│   ├── voice/                       # 안내 음성 (시계 방향 1~12, 재료 이름)
│   ├── photos/                      # 실물·실행 화면·학습 이미지
│   └── 3d-model/                    # 안경 프레임 (Fusion 360 / STEP / STL) + 렌더
├── docs/
│   ├── ARCHITECTURE.md              # 구성도, 검증된 흐름 vs 미완성 흐름
│   └── KNOWN_ISSUES.md              # 발견한 버그, 보안 스크러빙, 구조적 문제
└── tests/                           # pytest 95개
```

<br>

## 🚀 실행 방법 (재현 시 참고용)

> 실제 장비(Jetson Nano, Raspberry Pi)와 카메라, 커스텀 학습된 YOLOv5 가중치가 있어야
> 동작합니다. 학습된 가중치 파일(`best.pt`)은 하드웨어 오류로 별도 보관하지 못해 이
> 저장소에 포함되어 있지 않습니다 — 클래스 목록(`jetson/config.py`의 `CLASS_NAMES`)을
> 참고해 동일한 클래스로 재학습이 필요합니다.

```bash
# 공통: 의존성 설치 (각 보드에서)
pip install -r requirements.txt

# 젯슨나노: YOLOv5 저장소를 따로 clone (pip 패키지 아님)
git clone https://github.com/ultralytics/yolov5 ~/yolov5

# .env.example 을 복사해 스트림 주소·젯슨 IP·가중치 경로·GCP 인증·Picovoice 키를 채움
cp .env.example .env

# 1) 젯슨나노 — 서버 먼저
cd jetson && python ingredient_locator_server.py

# 2) 라즈베리파이 — 클라이언트
cd pi && python ingredient_locator_client.py
```

<br>

## 🔧 기술적 의사결정

| 결정 | 선택 | 이유 |
|---|---|---|
| 보드 구성 | Pi(안경) + Jetson(별도) 2대 | 안경은 가볍게, YOLO 연산은 GPU가 있는 Jetson이 전담 |
| 영상 전달 | motionEye MJPEG 스트림 | Pi에서 설정만으로 송출, Jetson은 `cv2.VideoCapture(URL)`로 바로 수신 |
| 위치 표현 | 손 기준 **시계 방향** | 화면 좌표가 아니라 사용자의 손을 기준으로 해야 바로 손을 뻗을 수 있음 |
| 보드 간 통신 | TCP 소켓 + 한 줄 응답 | 표준 라이브러리만으로 구현, 줄 단위라 메시지 경계가 명확 |
| 테스트 | 순수 로직을 별도 파일로 분리 | 장비 없이도 CI에서 핵심 판단(방향·통신 규칙)을 검증 |

<br>

## ⚠️ 한계점 / 배운 점

- YOLOv5 재료 탐지는 실제 젯슨나노 하드웨어에서 라이브로 동작을 확인했습니다 (위
  스크린샷 참고). 손 기준 상대 위치를 계산해 시계 방향으로 안내하는 아이디어 자체도
  구현했고, Jetson↔Pi 소켓 통신 + Google STT + 음성 안내까지 각 요소 기술은 개별적으로
  동작을 확인했습니다.
- 다만 웨이크워드 감지(Porcupine)까지 포함한 전체 파이프라인을 하나로 묶어 안정적으로
  자동 실행시키는 마지막 통합 단계는 완성하지 못했습니다. 실험적으로 시도했던 버전 중 하나
  (`experiments/wake_word_assistant.py`)는 Jetson·Pi 양쪽이 모두 서버로 동작해 서로 연결될
  수 없는 구조였다는 것도 정리 과정에서 뒤늦게 발견했습니다.
- 졸업 후 정리하면서 **테스트를 붙이려고 계산 부분을 작은 함수로 떼어내 하나씩 따져 보니**,
  방향이 180° 돌아가 있거나 계란을 절대 못 찾는 등 각 요소를 따로 확인할 때는 드러나지 않던
  버그가 나왔습니다. "부분별로 돌아간다"와 "전체가 맞게 돌아간다"는 다르다는 것, 그리고 코드를
  테스트할 수 있는 작은 단위로 나누는 일 자체가 그 간극을 드러낸다는 것을 배웠습니다.
- 2차 정리의 수정 사항은 실제 기기가 없어 **기기 위에서는 검증하지 못했습니다.**
- 음성 파일 경로가 실제 에셋 폴더 구조와 일부 어긋나는 문제는 기록만 하고 남겨 두었습니다.

<br>

## 📈 개선 방향

- 재료가 여러 개 보일 때 **가장 가까운 것** 또는 전부 안내
- 방향에 더해 **거리(가까움/멀리)** 안내
- 웨이크워드 → 질문 → 안내를 하나의 서비스로 통합하고 부팅 시 자동 실행
- 시연 영상 일부를 GIF로 README에 추가

<br>

## 🛠 Tech Stack

| 분류 | 기술 |
|---|---|
| Vision | YOLOv5 (커스텀 학습), OpenCV, PyTorch |
| Speech | Google Cloud Speech-to-Text, Picovoice Porcupine, ALSA(aplay) |
| Hardware | Jetson Nano, Raspberry Pi, ReSpeaker 2-Mics Pi HAT, motionEye |
| 3D 설계 | Autodesk Fusion 360, 3D 프린팅 |
| 통신 | Python `socket` (TCP) |
| Test / CI | pytest, GitHub Actions |
