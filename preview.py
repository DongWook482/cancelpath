#!/usr/bin/env python3
"""Local preview of the production build, using the same URL layout as GitHub Pages.

    /              -> ../userpage-repo/   (the dongwook482.github.io user site)
    /cancelpath/*  -> ./public/           (the CancelPath project site)

Build first, then serve:

    python3 generate.py
    python3 generate_root.py --out ../userpage-repo/index.html
    python3 preview.py            # http://127.0.0.1:8088/
"""

from __future__ import annotations

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
PREFIX = "/cancelpath"


class PreviewHandler(SimpleHTTPRequestHandler):
    project_dir: Path = ROOT / "public"
    user_dir: Path = ROOT.parent / "userpage-repo"

    def translate_path(self, path: str) -> str:
        clean = unquote(urlsplit(path).path)
        if clean == PREFIX or clean.startswith(PREFIX + "/"):
            base, rel = self.project_dir, clean[len(PREFIX):]
        else:
            base, rel = self.user_dir, clean
        base = base.resolve()
        target = base
        for part in rel.replace("\\", "/").split("/"):
            if part in ("", ".", "..") or ":" in part:
                continue
            target = target / part
        target = target.resolve()
        # Never serve anything outside the two site directories.
        if target != base and base not in target.parents:
            return str(base / "__not_found__")
        return str(target)

    def send_error(self, code, message=None, explain=None):  # noqa: D401
        if code == 404:
            page = self.project_dir / "404.html"
            if page.exists():
                body = page.read_bytes()
                self.send_response(404)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(body)
                return
        super().send_error(code, message, explain)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def main() -> None:
    parser = argparse.ArgumentParser(description="Preview the CancelPath production build locally.")
    parser.add_argument("--port", type=int, default=8088)
    parser.add_argument("--user-dir", type=Path, default=PreviewHandler.user_dir)
    args = parser.parse_args()
    PreviewHandler.user_dir = args.user_dir.resolve()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), partial(PreviewHandler))
    print(f"Preview: http://127.0.0.1:{args.port}/  and  http://127.0.0.1:{args.port}{PREFIX}/")
    server.serve_forever()


if __name__ == "__main__":
    main()
