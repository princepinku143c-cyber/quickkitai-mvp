import importlib
checks = {
    "browser_use": "browser_use",
    "paperqa": "paperqa",
}
for name, mod in checks.items():
    try:
        m = importlib.import_module(mod)
        print(f"{name}: OK")
    except Exception as e:
        print(f"{name}: FAIL - {e}")
