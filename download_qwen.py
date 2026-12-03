"""
Direct resumable downloader for Qwen2.5-0.5B-Instruct model weights
Downloads directly into huggingface cache with retry and progress indicator.
"""
import urllib.request
import os
import sys
from pathlib import Path

URL = "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/resolve/main/model.safetensors"
CACHE_DIR = Path.home() / ".cache" / "huggingface" / "hub" / "models--Qwen--Qwen2.5-0.5B-Instruct" / "snapshots" / "7ae557604adf67be50417f59c2c2f167def9a775"
DEST_FILE = CACHE_DIR / "model.safetensors"
PART_FILE = CACHE_DIR / "model.safetensors.part"

CACHE_DIR.mkdir(parents=True, exist_ok=True)

if DEST_FILE.exists() and DEST_FILE.stat().st_size > 900 * 1024 * 1024:
    print("model.safetensors already completely downloaded!")
    sys.exit(0)

existing_size = PART_FILE.stat().st_size if PART_FILE.exists() else 0
print(f"Starting download from byte {existing_size / (1024*1024):.2f} MB...")

headers = {"User-Agent": "MindLogDownloader/1.0"}
if existing_size > 0:
    headers["Range"] = f"bytes={existing_size}-"

req = urllib.request.Request(URL, headers=headers)

try:
    with urllib.request.urlopen(req, timeout=30) as resp, open(PART_FILE, "ab") as f:
        total_header = resp.headers.get("Content-Length")
        total = int(total_header) + existing_size if total_header else None

        downloaded = existing_size
        chunk_size = 1024 * 1024 # 1MB chunks

        while True:
            chunk = resp.read(chunk_size)
            if not chunk:
                break
            f.write(chunk)
            downloaded += len(chunk)
            if total:
                percent = (downloaded / total) * 100
                print(f"\rProgress: {downloaded / (1024*1024):.1f} / {total / (1024*1024):.1f} MB ({percent:.1f}%)", end="", flush=True)

    print("\nDownload complete! Finalizing file...")
    if DEST_FILE.exists():
        DEST_FILE.unlink()
    PART_FILE.rename(DEST_FILE)
    print("Successfully saved to:", DEST_FILE)
except Exception as e:
    print(f"\nDownload interrupted ({e}). Can resume later!")
    sys.exit(1)
