"""Làm app/web/logo.ico từ app/web/logo.png (chạy lại khi đổi logo): python app/test/ci/lam_ico.py"""
from pathlib import Path

from PIL import Image

WEB = Path(__file__).resolve().parents[2] / "web"
CO = [16, 20, 24, 32, 40, 48, 64, 128, 256]
Image.open(WEB / "logo.png").convert("RGBA").save(WEB / "logo.ico", sizes=[(c, c) for c in CO])
print(WEB / "logo.ico", (WEB / "logo.ico").stat().st_size, "byte")
