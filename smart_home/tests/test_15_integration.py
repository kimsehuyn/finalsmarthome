"""통합 스모크 안내 — 재조립 Step 11 직전 확인용."""
import config

print("=== REBUILD Step 11 (integration) ===")
print("1) Ctrl+C if a test is running")
print("2) Run main.py (or soft reboot with Ctrl+D)")
print("3) Look for BLE name ESP_hyun / SYSTEM ready")
print("4) Connect existing web app via Settings > Bluetooth")
print("Do NOT change smart_home_web — keep app features as-is.")
print("FEATURES =", config.FEATURES)
print("")
print("Rebuild order: see REBUILD_GUIDE.md")
print("  Step2 test_00 -> Step3 test_05 -> Step4 test_06")
print("  Step5 test_04 -> Step6 test_01/03/02")
print("  Step7 test_11 -> Step8 test_12")
print("  Step9 test_07/08 -> Step10 test_09/10")
print("  Step11 main.py + web BLE")
