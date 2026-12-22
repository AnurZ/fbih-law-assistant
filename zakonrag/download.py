"""python -m zakonrag.download  ->  fetch missing PDFs and check they are the expected files"""
import hashlib
import urllib.request

import yaml

from .versions import DATA


def main():
    for s in yaml.safe_load((DATA / "sources.yaml").read_text("utf-8")):
        if "file" not in s:
            continue
        path = DATA / "raw" / s["file"]
        if not path.exists():
            request = urllib.request.Request(s["url"], headers={"User-Agent": "Mozilla/5.0"})
            path.write_bytes(urllib.request.urlopen(request, timeout=60).read())
        ok = hashlib.sha256(path.read_bytes()).hexdigest() == s["sha256"]
        print(f"{s['id']:>7}  {path.name}  {'ok' if ok else 'CHANGED - review before using'}")


if __name__ == "__main__":
    main()
