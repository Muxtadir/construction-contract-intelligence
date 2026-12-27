"""Fetch a pinned, public Apache-2.0 model during image build."""

import hashlib
import sys
import time
from pathlib import Path
import httpx

URL = "https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF/resolve/09816acd5d99df7be770d85ea30822623dab342c/SmolLM2-135M-Instruct-Q4_K_M.gguf"
DIGEST = "2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d"

if __name__ == "__main__":
    target = Path(sys.argv[1])
    tmp = target.with_suffix(".part")
    for attempt in range(3):
        try:
            digest = hashlib.sha256()
            with (
                httpx.stream("GET", URL, follow_redirects=True, timeout=90) as response,
                tmp.open("wb") as f,
            ):
                response.raise_for_status()
                for block in response.iter_bytes():
                    digest.update(block)
                    f.write(block)
            if digest.hexdigest() != DIGEST:
                raise ValueError("Model checksum mismatch")
            tmp.replace(target)
            break
        except httpx.HTTPError:
            if attempt == 2:
                raise SystemExit("Model download failed") from None
            time.sleep(2**attempt)
