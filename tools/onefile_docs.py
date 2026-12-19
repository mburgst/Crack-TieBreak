"""Generate our concise, source-checked playing guide for the v02 reader.

This is newly written guidance, not a transcription of the original manual.
Original-manual scans and provenance are retained under research/manual.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Explicit short lines avoid both accidental 40-column wrapping and PETSCII
# ambiguities. Leave rows 22-24 free for the reader's navigation footer.
PAGES = [
    ("1. STARTING THIS EDITION", [
        "Choose PLAY at startup, or open this",
        "guide first. RETURN here continues to",
        "the title and game without reloading.",
        "",
        "Startup: 1-3 change trainer options.",
        "V selects your save/load drive.",
        "All trainers begin OFF or DEFAULT.",
        "",
        "Original menus use joystick PORT 1:",
        "move the ball cursor, FIRE confirms.",
        "The first character is normally HUMAN.",
        "Select COMPUTER for an AI opponent.",
        "",
        "This guide: N or SPACE = next page.",
        "P = previous. M = startup menu.",
        "RETURN = continue into the game.",
    ]),
    ("2. CHOOSING A GAME", [
        "TRAINING lets you practise singles",
        "or doubles with human or computer",
        "players. Choose racquets, match",
        "length and court surface.",
        "",
        "WORLD TOURNAMENT changes your",
        "ranking. TOURNAMENT makes a separate",
        "competition with its own progress.",
        "",
        "For extra human players, assign the",
        "ports requested by the game. Four",
        "joysticks need a compatible adapter.",
        "",
        "During play: RUN/STOP pauses.",
        "Q ends the current match early.",
    ]),
    ("3. THE STROKES", [
        "The computer runs your player toward",
        "the ball. You control the shot.",
        "",
        "Hold a direction for the backswing;",
        "return the stick to CENTRE to hit.",
        "",
        "UP     : service / ordinary stroke",
        "LEFT   : stop shot",
        "RIGHT  : topspin",
        "DOWN   : lob",
        "",
        "Forehand or backhand is automatic.",
        "Timing the release changes the angle.",
        "Hold FIRE before the backswing and",
        "through impact for a longer shot.",
        "",
        "Practise the release timing first.",
    ]),
    ("4. SHOT TACTICS", [
        "An earlier or later impact sends the",
        "ball toward different sides. The",
        "forehand/backhand reverses the angle.",
        "",
        "A stop shot draws the opponent in.",
        "Topspin carries the ball on quickly.",
        "A lob can pass an opponent at the net.",
        "",
        "For a smash, when your player looks",
        "up at a high ball, hold FIRE, push UP",
        "and release the stick.",
        "",
        "At the net, avoid FIRE for a short",
        "volley. Court surfaces affect bounce",
        "and speed, so adjust your timing.",
    ]),
    ("5. TENNIS SCORING", [
        "Points count LOVE, 15, 30, 40, GAME.",
        "At DEUCE, win two points in a row:",
        "ADVANTAGE, then GAME.",
        "",
        "A set normally needs six games and",
        "a two-game lead. At 6-6, a tie-break",
        "decides the set: reach seven points",
        "with a two-point lead.",
        "",
        "Serve diagonally into the service",
        "box. Two faults lose the point.",
        "A ball on a line is in. The ball may",
        "bounce only once before your return.",
        "",
        "Best of three needs TWO sets to win.",
        "Best of five needs THREE sets to win.",
    ]),
    ("6. KEEPING YOUR PROGRESS", [
        "After startup, you can keep playing",
        "without the program disk.",
        "",
        "To keep progress across resets, mount",
        "a writable save disk on the device",
        "selected with V before starting.",
        "",
        "WORLD TOURNAMENT uses ranking file W.",
        "LOAD OLD RANKING restores that file.",
        "TOURNAMENT uses slots A, B and C.",
        "Use its continue/save choices.",
        "",
        "Missing or invalid saves leave your",
        "current data unchanged.",
        "A RED BORDER SIGNALS A DISK ERROR.",
        "Keep the disk writable when saving.",
        "Never reset while a save is active.",
    ]),
    ("7. OUR TRAINER OPTIONS", [
        "1: NEVER LOSE A POINT",
        "   OFF / player or team 1 / team 2.",
        "2: WIN EVERY SET",
        "   OFF / player or team 1 / team 2.",
        "3: SETS TO WIN",
        "   DEFAULT / first to 1, 2 or 3.",
        "",
        "The set option decides the completed",
        "set if the two winner options name",
        "different sides. Displayed scores",
        "are adjusted to match that result.",
        "",
        "First to three allows five played",
        "sets, the original table's limit.",
        "",
        "Game: STARBYTE / OCEAN, 1989-1990.",
        "This guide is newly written for v02.",
    ]),
]


def generate(output: Path):
    lines = ["; Generated by tools/onefile_docs.py; newly written playing guide.",
             f"DOCS_PAGE_COUNT = {len(PAGES)}", "docs_page_lo:",
             ".byte " + ",".join(f"<docs_page_{i}" for i in range(len(PAGES))),
             "docs_page_hi:",
             ".byte " + ",".join(f">docs_page_{i}" for i in range(len(PAGES)))]
    text_bytes = 0
    for page, (title, body) in enumerate(PAGES):
        title = title.upper()
        body = [line.upper() for line in body]
        assert len(title) <= 38 and len(body) <= 18
        assert all(len(line) <= 38 for line in body), (title, [(x,len(x)) for x in body if len(x)>38])
        text = title + "\r\r" + "\r".join(body)
        assert all(32 <= ord(c) <= 90 or c == "\r" for c in text)
        raw = text.encode("ascii") + b"\0"
        text_bytes += len(raw)
        lines.append(f"docs_page_{page}:")
        for off in range(0, len(raw), 24):
            lines.append(".byte " + ",".join(f"${x:02x}" for x in raw[off:off+24]))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines)+"\n", encoding="ascii")
    report = {"pages": len(PAGES), "text_bytes": text_bytes,
              "max_body_columns": max(len(x) for _,body in PAGES for x in body),
              "max_body_lines": max(len(body) for _,body in PAGES),
              "generated_include_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
              "content": [{"title": title, "lines":body} for title,body in PAGES],
              "sources": ["https://www.c64games.de/phpseiten/spieledetail.php?filnummer=430",
                          "https://www.c64games.de/hugo.php?helpfiles=%2Fa%2Fadidas_championship_tie-break_anl.zip"],
              "source_note": "New concise playing guide. Original Ocean C64 manual checked for shot controls; C64 port/menu/pause keys checked against this project's original game and native tests. Save and trainer instructions describe our own edition."}
    output.with_suffix(".json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k not in ["content","sources"]},indent=2))
    return report


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,default=ROOT/"build/onefile-v02/docs_pages.inc")
    args=parser.parse_args()
    generate(args.output)
