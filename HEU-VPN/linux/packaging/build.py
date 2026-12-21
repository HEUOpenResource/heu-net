#!/usr/bin/python3
"""Build the amd64 launcher without root, Docker, network or package hooks."""
import hashlib
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile

PACKAGING = Path(__file__).resolve().parent
ROOT = PACKAGING.parent
NAME = "heu-vpn-launcher"


def build(dest):
    app = runpy.run_path(str(ROOT / "heuvpn"))
    version = app["RELEASE"]
    package = f"{NAME}_{version}_amd64.deb"
    dest.mkdir(parents=True, exist_ok=True)
    # A stable timestamp makes two builds of the same source comparable.
    epoch = int(os.environ.get("SOURCE_DATE_EPOCH", "1797811200"))
    with tempfile.TemporaryDirectory(dir=dest) as temp:
        tree = Path(temp, "root")
        private = tree / "usr/lib" / NAME
        doc = tree / "usr/share/doc" / NAME
        menu = tree / "usr/share/applications"
        commands = tree / "usr/bin"
        control = tree / "DEBIAN"
        for folder in (private, doc, menu, commands, control):
            folder.mkdir(parents=True)
        for name in ("heuvpn", "start.html", *app["FILES"]):
            shutil.copyfile(ROOT / name, private / name)
        (private / "heuvpn").chmod(0o755)
        (commands / "heuvpn").symlink_to(f"../lib/{NAME}/heuvpn")
        shutil.copyfile(ROOT / "README.md", doc / "README.md")
        shutil.copyfile(PACKAGING / "copyright", doc / "copyright")
        desktop = NAME + ".desktop"
        shutil.copyfile(PACKAGING / desktop, menu / desktop)
        subprocess.run(["desktop-file-validate", menu / desktop], check=True)
        size = 0
        sums = []
        for path in sorted((tree / "usr").rglob("*")):
            if path.is_symlink() or path.is_file():
                size += (path.lstat().st_size + 1023) // 1024
            else:
                size += 1
            if path.is_file() and not path.is_symlink():
                md5 = hashlib.md5(path.read_bytes()).hexdigest()
                sums.append(f"{md5}  {path.relative_to(tree)}\n")
        (control / "md5sums").write_text("".join(sums))
        fields = (PACKAGING / "control").read_text()
        (control / "control").write_text(fields.format(version=version, size=size))
        for path in [tree, *tree.rglob("*")]:
            if not path.is_symlink():
                path.chmod(0o755 if path.is_dir() or path == private / "heuvpn" else 0o644)
            os.utime(path, (epoch, epoch), follow_symlinks=False)
        out = Path(temp, package)
        subprocess.run(["dpkg-deb", "--root-owner-group", "-Zxz", "--build", tree, out],
                       env=dict(os.environ, SOURCE_DATE_EPOCH=str(epoch)), check=True)
        out.chmod(0o644)
        digest = hashlib.sha256(out.read_bytes()).hexdigest()
        out.replace(dest / package)
        (dest / (package + ".sha256")).write_text(f"{digest}  {package}\n")
        return dest / package


if __name__ == "__main__":
    print(build(ROOT / "dist"))
