# -*- coding: utf-8 -*-
"""
Repack the official Antigravity Proxy VSIX (x64) without the input-box skin feature.

Why a repack instead of .\build.ps1: the native payloads (version.dll / agy-acp-proxy.exe)
are produced by a C++ toolchain this machine does not have. Those binaries are unrelated to
the skin feature (the skin is a pure-JS file that the DLL hooks load only "if present"), so we
reuse the official release artifacts and swap in the modified JS layer from this fork.

Usage: python build-noskins-vsix.py <official.vsix> <output.vsix>
"""
import hashlib
import os
import re
import subprocess
import sys
import tempfile
import zipfile

SKIN_NAME = "input-skins.js"
EXT_JS = "extension/extension.js"
FORK_EXT_JS = os.path.join("resources", "ide-extension", "extension.js")
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def git_show_head(path):
    return subprocess.run(["git", "show", "HEAD:resources/ide-extension/extension.js"], cwd=REPO, check=True,
                          capture_output=True).stdout


def main(src, dst):
    with tempfile.TemporaryDirectory(prefix="agp-noskins-") as tmp:
        with zipfile.ZipFile(src) as z:
            infos = z.infolist()
            names = [i.filename for i in infos]
            z.extractall(tmp)

        # 1) The official extension.js must equal the fork's pre-change version, otherwise the
        #    official release is not built from this fork HEAD and swapping the file is unsafe.
        official = open(os.path.join(tmp, EXT_JS), "rb").read()
        fork_head = git_show_head(FORK_EXT_JS)
        # The release pipeline checks out with CRLF while git blobs are LF: compare normalized.
        if official.replace(b"\r\n", b"\n") != fork_head.replace(b"\r\n", b"\n"):
            raise SystemExit("ABORT: official extension.js differs from fork HEAD; refusing to swap")

        # 2) Remove the skin script everywhere it ships, and make sure nothing still references it.
        removed = []
        for root, _dirs, files in os.walk(tmp):
            for f in files:
                if f.lower() == SKIN_NAME:
                    p = os.path.join(root, f)
                    removed.append(os.path.relpath(p, tmp).replace(os.sep, "/"))
                    os.remove(p)
        if not removed:
            raise SystemExit("ABORT: no %s found in the source VSIX" % SKIN_NAME)

        fork_new = open(os.path.join(REPO, FORK_EXT_JS), "rb").read()
        with open(os.path.join(tmp, EXT_JS), "wb") as fh:
            fh.write(fork_new)

        leftovers = []
        for root, _dirs, files in os.walk(tmp):
            for f in files:
                if not f.endswith((".js", ".json", ".css", ".html")):
                    continue
                p = os.path.join(root, f)
                try:
                    text = open(p, "r", encoding="utf-8").read()
                except UnicodeDecodeError:
                    continue
                if "input-skins" in text:
                    leftovers.append(os.path.relpath(p, tmp).replace(os.sep, "/"))
        if leftovers:
            raise SystemExit("ABORT: leftover references to input-skins: %s" % leftovers)

        # 3) Re-zip preserving the original entry order, names and compression.
        if os.path.exists(dst):
            os.remove(dst)
        changed = set(removed) | {EXT_JS}
        with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as out:
            for info in infos:
                if info.filename in removed:
                    continue
                out.write(os.path.join(tmp, info.filename), info.filename)

        # 4) Verify: every untouched entry is byte-identical to the official package.
        with zipfile.ZipFile(src) as a, zipfile.ZipFile(dst) as b:
            assert b.testzip() is None, "corrupt zip entry"
            b_names = set(b.namelist())
            assert not any(SKIN_NAME in n for n in b_names), "skin file still present"
            assert "[Content_Types].xml" == b.infolist()[0].filename, "[Content_Types].xml must be first"
            assert all("\\" not in n for n in b_names), "backslash in entry name"
            for n in b_names:
                if n in changed:
                    continue
                ha = hashlib.sha256(a.read(n)).hexdigest()
                hb = hashlib.sha256(b.read(n)).hexdigest()
                assert ha == hb, "content drift in untouched entry: %s" % n
            for n in changed - set(removed):
                assert n in b_names
            count = len(b_names)

    print("removed entries :")
    for r in removed:
        print("   -", r)
    print("replaced        : %s (fork version, %d bytes)" % (EXT_JS, len(fork_new)))
    print("entries         : %d -> %d" % (len(names), count))
    print("output          : %s (%d bytes)" % (dst, os.path.getsize(dst)))
    print("sha256          : %s" % hashlib.sha256(open(dst, "rb").read()).hexdigest())


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]))
