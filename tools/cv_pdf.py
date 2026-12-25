#!/usr/bin/env python3
"""Prints cv.html to backend/ask/cv.pdf, the file people get after the captcha. Same words as the page, no phone number.
The file is git-ignored; it goes live with the next deploy of the backend.
Usage: python3 tools/dev.py 8797 in one terminal, then python3 tools/cv_pdf.py"""
import os
import subprocess
import tempfile

out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend/ask/cv.pdf")
with tempfile.TemporaryDirectory() as profile:
    subprocess.run(["google-chrome-stable", "--headless=new", "--user-data-dir=" + profile, "--no-pdf-header-footer", "--virtual-time-budget=2500",
                    "--print-to-pdf=" + out, "http://127.0.0.1:8797/cv.html"], check=True, stderr=subprocess.DEVNULL, timeout=40)
print("written:", out)
