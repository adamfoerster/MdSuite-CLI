"""``mdx <app> <command>`` — read and write the MdSuite Markdown vaults from the terminal.

A thin layer over ``mdsuite_api`` (which owns the on-disk formats), so what the CLI writes the
apps read, and vice versa. Output is JSON (pass ``--text`` for readable text where it makes sense).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

try:
    from mdsuite_api import config
    from mdsuite_api.common import BadRequest, Conflict, NotFound
    from mdsuite_api.server import APPS
except ImportError:  # sibling checkout fallback: ../MdSuite-API
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "MdSuite-API"))
    from mdsuite_api import config  # type: ignore
    from mdsuite_api.common import BadRequest, Conflict, NotFound  # type: ignore
    from mdsuite_api.server import APPS  # type: ignore

from . import commands


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="mdx", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--text", action="store_true", help="human-readable output when available")
    for app in APPS:
        ap.add_argument(f"--{app}", metavar="FOLDER", help=f"{app} vault folder (env MD{app.upper()}_VAULT)")
    sub = ap.add_subparsers(dest="app", metavar="APP")
    cf = sub.add_parser("config", help="show or set the app folders")
    cf.add_argument("--show", action="store_true")
    cf.add_argument("--set", nargs=2, action="append", metavar=("APP", "FOLDER"))
    for app, register in commands.REGISTRY.items():
        p = sub.add_parser(app, help=f"Md{app.capitalize()} vault")
        register(p.add_subparsers(dest="cmd", metavar="COMMAND", required=True))
    return ap


def resolve_paths(a) -> dict:
    paths = dict(config.load() or {})
    for app in APPS:
        v = getattr(a, app, None) or os.environ.get(f"MD{app.upper()}_VAULT")
        if v:
            paths[app] = v
    return paths


def emit(result, text: bool) -> None:
    if result is None:
        return
    if text and isinstance(result, str):
        print(result)
    else:
        print(json.dumps(result, indent=2, ensure_ascii=False))


def main(argv=None) -> int:
    ap = build_parser()
    a = ap.parse_args(argv)
    if not a.app:
        ap.print_help()
        return 2
    try:
        if a.app == "config":
            saved = config.load() or {}
            for app, folder in a.set or []:
                if app not in APPS:
                    raise BadRequest(f"unknown app: {app}")
                if not Path(folder).is_dir():
                    raise BadRequest(f"folder not found: {folder}")
                saved[app] = str(Path(folder).resolve())
            if a.set:
                config.save(saved)
            emit({"file": str(config.config_path()), "paths": saved}, False)
            return 0
        paths = resolve_paths(a)
        folder = paths.get(a.app)
        if not folder:
            raise BadRequest(f"{a.app} folder not configured: use --{a.app} FOLDER, "
                             f"MD{a.app.upper()}_VAULT or 'mdx config --set {a.app} FOLDER'")
        if not Path(folder).is_dir():
            raise BadRequest(f"{a.app} folder does not exist: {folder}")
        store = APPS[a.app](Path(folder))
        emit(a.func(store, a), a.text)
        return 0
    except (BadRequest, Conflict) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except NotFound as e:
        print(f"not found: {e}", file=sys.stderr)
        return 1
    except BrokenPipeError:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
