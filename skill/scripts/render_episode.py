#!/usr/bin/env python3
"""Render a standalone 9:16 WeChat Channels recording page from a JSON config."""
import argparse
import html
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "assets" / "video-template.html"


def load_config(path: pathlib.Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        cfg = json.load(f)
    required = ["episode", "title_main", "title_highlight", "title_sub", "alerts"]
    missing = [k for k in required if k not in cfg]
    if missing:
        raise ValueError("config missing keys: " + ", ".join(missing))
    if not isinstance(cfg["alerts"], list) or not cfg["alerts"]:
        raise ValueError("config.alerts must be a non-empty list")
    return cfg


def render(cfg: dict) -> str:
    text = TEMPLATE.read_text(encoding="utf-8")
    episode = int(cfg["episode"])
    values = {
        "__EPISODE__": html.escape(str(episode)),
        "__ALERTS_JSON__": json.dumps(cfg, ensure_ascii=False).replace("</", "<\\/"),
    }
    total = 3.5 + len(cfg.get("alerts") or []) * 6 + (8 if cfg.get("verdict") else 0) + 6
    text = text.replace("<body>", '<body data-total="%s">' % total)
    for key, value in values.items():
        text = text.replace(key, value)
    return text


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, help="path to episode JSON config")
    parser.add_argument("--output", required=True, help="path to output HTML file")
    args = parser.parse_args()

    try:
        cfg = load_config(pathlib.Path(args.config))
        rendered = render(cfg)
        out = pathlib.Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(rendered, encoding="utf-8")
    except Exception as exc:
        print("render failed: " + str(exc), file=sys.stderr)
        return 1

    print(str(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
