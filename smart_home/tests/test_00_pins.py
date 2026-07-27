"""핀 상수 출력 — ESP32에서 실행. 재조립 Step 2."""
import pins

NAMES = [n for n in dir(pins) if n.startswith("PIN_")]
print("=== pins ===")
for n in sorted(NAMES):
    print("%s = %s" % (n, getattr(pins, n)))
used = [getattr(pins, n) for n in NAMES]
dups = [p for p in used if used.count(p) > 1]
ok = True
if dups:
    print("WARNING duplicates:", set(dups))
    ok = False
else:
    print("OK no duplicate pin numbers among PIN_*")

door = pins.PIN_DOOR_SERVO
window = pins.PIN_WINDOW_SERVO
print("rebuild check: door=%s (expect 16/RX2), window=%s (expect 13/D13)" % (door, window))
if door != 16:
    print("FAIL: PIN_DOOR_SERVO must be 16 — re-upload pins.py")
    ok = False
if window != 13:
    print("FAIL: PIN_WINDOW_SERVO must be 13 — re-upload pins.py")
    ok = False

if ok:
    print("STEP2 PASS")
else:
    print("STEP2 FAIL")
