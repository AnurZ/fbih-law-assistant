"""python -m zakonrag.download  ->  fetch missing PDFs and check they are the expected files"""
import hashlib
import urllib.request

from .versions import DATA, laws


def main():
    for law in laws().values():
        for s in law.read("sources"):
            if "file" not in s:
                continue
            path = DATA / law.id / "raw" / s["file"]
            if not path.exists():
                request = urllib.request.Request(s["url"], headers={"User-Agent": "Mozilla/5.0"})
                path.write_bytes(urllib.request.urlopen(request, timeout=60).read())
            ok = hashlib.sha256(path.read_bytes()).hexdigest() == s["sha256"]
            print(f"{law.id:4} {path.name}  {'ok' if ok else 'CHANGED - review before using'}  {s['id']}")


if __name__ == "__main__":
    main()
