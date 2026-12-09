#!/usr/bin/env python3
"""Build unsigned XML .shortcut plists from uploads/*.txt spec files.

Spec format: blocks separated by a line that is exactly '==='.
In each block the first non-empty line is the shortcut Name; every other
non-empty line is an action identifier, optionally 'identifier | key=value | key=value'.
Lines starting with '#' are ignored.
"""
import glob
import os
import plistlib
import re
import sys
import uuid

UPLOADS = "uploads"
OUT_DIR = os.path.join("processed", "built_shortcuts")


def sanitize(name):
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name.strip()).strip("._")
    return name or "Unnamed"


def parse_blocks(text):
    blocks, cur = [], []
    for line in text.splitlines():
        if line.strip() == "===" and line == "===":
            blocks.append(cur)
            cur = []
        else:
            cur.append(line)
    blocks.append(cur)
    out = []
    for b in blocks:
        lines = [l.strip() for l in b if l.strip() and not l.strip().startswith("#")]
        if lines:
            out.append(lines)
    return out


def build_action(line):
    parts = [p.strip() for p in line.split("|")]
    ident = parts[0]
    params = {}
    for p in parts[1:]:
        if "=" in p:
            k, v = p.split("=", 1)
            params[k.strip()] = v.strip()
    params.setdefault("UUID", str(uuid.uuid5(uuid.NAMESPACE_URL, line)).upper())
    return {
        "WFWorkflowActionIdentifier": ident,
        "WFWorkflowActionParameters": params,
    }


def build_shortcut(lines):
    return {
        "WFWorkflowActions": [build_action(l) for l in lines[1:]],
        "WFWorkflowClientVersion": "900",
        "WFWorkflowMinimumClientVersion": 900,
        "WFWorkflowMinimumClientVersionString": "900",
        "WFWorkflowIcon": {
            "WFWorkflowIconStartColor": 431817727,
            "WFWorkflowIconGlyphNumber": 59511,
        },
        "WFWorkflowTypes": [],
        "WFWorkflowInputContentItemClasses": [
            "WFStringContentItem",
            "WFURLContentItem",
            "WFGenericFileContentItem",
        ],
        "WFWorkflowImportQuestions": [],
        "WFWorkflowOutputContentItemClasses": [],
    }


def main():
    files = sorted(glob.glob(os.path.join(UPLOADS, "*.txt")))
    if not files:
        print("No spec files found in uploads/")
        return 0
    os.makedirs(OUT_DIR, exist_ok=True)
    built = 0
    for f in files:
        with open(f, encoding="utf-8") as fh:
            text = fh.read()
        for lines in parse_blocks(text):
            name = lines[0]
            path = os.path.join(OUT_DIR, sanitize(name) + ".shortcut")
            with open(path, "wb") as out:
                plistlib.dump(build_shortcut(lines), out, fmt=plistlib.FMT_XML)
            print("built", path, "(%d actions)" % (len(lines) - 1))
            built += 1
    print("Total built:", built)
    return 0


if __name__ == "__main__":
    sys.exit(main())
