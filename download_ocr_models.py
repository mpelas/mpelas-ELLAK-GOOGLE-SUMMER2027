from __future__ import annotations

from pathlib import Path
from urllib.request import urlretrieve

ROOT = Path(__file__).resolve().parent
FILES = {
    ".ocr/models/languages/greek/rec.onnx": (
        "https://huggingface.co/monkt/paddleocr-onnx/resolve/main/"
        "languages/greek/rec.onnx"
    ),
    ".ocr/models/languages/greek/dict.txt": (
        "https://huggingface.co/monkt/paddleocr-onnx/resolve/main/"
        "languages/greek/dict.txt"
    ),
    ".ocr/tessdata/ell.traineddata": (
        "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/"
        "ell.traineddata"
    ),
    ".ocr/tessdata/eng.traineddata": (
        "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/"
        "eng.traineddata"
    ),
}


def main() -> None:
    for relative_path, url in FILES.items():
        target = ROOT / relative_path
        if target.is_file():
            print(f"Already present: {target}")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        print(f"Downloading {relative_path}...")
        urlretrieve(url, target)
        print(f"Saved {target} ({target.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
