# 우리집 AI — React 웹앱

ESP32 스마트홈과 BLE로 연결하는 웹 UI입니다.

## 실행

```bash
cd smart_home_web
npm install
npm run dev
```

브라우저에서 `http://127.0.0.1:5173` 을 엽니다.

## 화면

| 경로 | 내용 |
|------|------|
| `/` | 홈 |
| `/devices` | 전체 기기 |
| `/door` `/window` `/package` `/light` `/alarm` | 상세 제어 |
| `/ai` | AI 비서 |
| `/environment` | 환경 모니터 |
| `/activity` | 활동 기록 |
| `/notifications` | 알림 |
| `/settings` | 설정 · BLE 연결 |
| `/offline` | 연결 오류 |

## 펌웨어 재조립

회로·ESP32를 처음부터 다시 할 때: [`../smart_home/REBUILD_GUIDE.md`](../smart_home/REBUILD_GUIDE.md)
