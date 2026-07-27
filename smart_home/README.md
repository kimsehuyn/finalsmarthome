# ESP32 통합 스마트홈 (MicroPython)

로컬 펌웨어: 자동문 · 빗물 창문 · 택배 감지 · OLED · 조명/알람 · BLE.

## 처음부터 다시 조립할 때 (추천)

회로를 전부 빼고 다시 연결할 때는 **한 단계씩** 진행합니다.

→ **[REBUILD_GUIDE.md](REBUILD_GUIDE.md)** 를 순서대로 따르세요.

요약:
1. 배선 전부 제거 + Thonny에서 `main` 중지 (Ctrl+C)
2. `smart_home/` 내용을 장치 **루트**에 업로드
3. `test_00` → 문 서보(RX2) → 창문(D13) → RGB/부저 → I2C → … → 마지막에 `main.py` + 웹 BLE
4. **웹 앱(`smart_home_web`)은 수정하지 않음**

## Thonny에서 ESP32 파일 지우고 다시 올릴 때

1. 장치(오른쪽)에서 `config.py`, `main.py`, `tests/` 등 **전부 삭제**
2. PC의 `smart_home/` **안 내용**을 장치 **루트**에 Upload
3. `smart_home` 폴더 이름으로 통째로 넣지 말 것
4. Ctrl+D → Ctrl+C (`main` 중지)
5. [`REBUILD_GUIDE.md`](REBUILD_GUIDE.md) Step 2부터 진행

## 평소 실행

1. Thonny로 ESP32에 MicroPython 확인
2. `smart_home/` 내용을 보드 루트에 업로드
3. `main.py` 실행 → 시리얼에 `boot` / `core modules ready`
4. 웹에서 BLE로 `ESP_hyun` 연결

## 핀 (핵심)

| 기능 | GPIO | 쉴드 |
|------|------|------|
| 문 서보 | **16** | **RX2** |
| 창문 서보 | **13** | **D13** |

전체 표는 `REBUILD_GUIDE.md` 또는 `pins.py`.

## 비밀번호

자동문: `1 → 1 → 1 → 1`
