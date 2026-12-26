#!/usr/bin/env python3
"""Pack the program into dist/ram-rent-VERSION.tar and keep the checksum inside install.sh in step.

    python3 scripts/build_release.py           build, and fail if install.sh holds another checksum
    python3 scripts/build_release.py --write   build, and write the new checksum into install.sh

The same files always give the same bytes: fixed order, dates, owners and rights, and no compression.
"""
import hashlib
import io
import os
import re
import sys
import tarfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def version():
    with open(os.path.join(ROOT, "ramrent", "__init__.py"), encoding="utf-8") as f:
        return re.search(r'__version__ = "([^"]+)"', f.read()).group(1)


def files():
    parts = [("ramrent", ".py"), ("ramrent/data", ".csv")]
    return ["LICENSE", "main.py"] + [d + "/" + n for d, end in parts for n in sorted(os.listdir(os.path.join(ROOT, d))) if n.endswith(end)]


def pack():
    """Return the bytes of the archive."""
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w", format=tarfile.USTAR_FORMAT) as tar:
        for name in files():
            with open(os.path.join(ROOT, name), "rb") as f:
                body = f.read()
            info = tarfile.TarInfo("ram-rent-%s/%s" % (version(), name))
            info.size, info.mode, info.mtime = len(body), 0o644, 0
            tar.addfile(info, io.BytesIO(body))
    return out.getvalue()


def main():
    body = pack()
    digest = hashlib.sha256(body).hexdigest()
    os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
    path = os.path.join(ROOT, "dist", "ram-rent-%s.tar" % version())
    with open(path, "wb") as f:
        f.write(body)
    script = os.path.join(ROOT, "install.sh")
    with open(script, encoding="utf-8") as f:
        text = f.read()
    new = re.sub(r'SHA256="[0-9a-f]*"', 'SHA256="%s"' % digest, text)
    new = re.sub(r'VERSION="[^"]*"', 'VERSION="%s"' % version(), new)
    if "--write" in sys.argv and new != text:
        with open(script, "w", encoding="utf-8") as f:
            f.write(new)
        text = new
    same = new == text
    print("%s\n%s\n%s" % (path, digest, "install.sh matches" if same else "install.sh holds another version or checksum, run with --write"))
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
