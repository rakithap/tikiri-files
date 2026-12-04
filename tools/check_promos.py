#!/usr/bin/env python3
"""
check_promos.py

Checks a promos.json before it goes up on the site (or into the bundle), the way the
apps will read it, so a typo never takes the hub blocks down for a day.

    python3 tools/check_promos.py                      the bundled Tikiri/promos.json
    python3 tools/check_promos.py path/to/promos.json  a file about to be uploaded

Exit code 0 means every slot would decode in both apps. A warning is something the
apps tolerate (they drop the slot or ignore the field) but you probably did not mean.
See ../Tikiri-2.0-Hub-Promos-Spec.md for the schema.
"""
import json
import os
import re
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCHEMA = 1
KINDS = {"house", "partner"}
PLACEMENTS = {"afterFlashcards", "afterWordOfTheDay", "afterToyBox", "afterScanner", "end"}
MODES = {"little", "big"}
PLATFORMS = {"ios", "android"}
TONES = {"sage", "sky", "lilac", "peach", "coral", "marigold", "butter", "rose", "peri",
         "mint", "teal", "slate", "olive", "sand"}
KNOWN = {"id", "kind", "enabled", "title", "subtitle", "tag", "button", "art", "tone", "words",
         "placement", "modes", "platforms", "start", "end", "minAppVersion", "links", "sheet"}
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
VERSION = re.compile(r"^\d+(\.\d+){0,2}$")


def day(text):
    if not isinstance(text, str) or not DAY.match(text):
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "Tikiri", "promos.json")
    errors, warnings = [], []
    E, W = errors.append, warnings.append
    try:
        with open(path, encoding="utf-8") as f:
            raw = f.read()
        root = json.loads(raw)
    except (OSError, ValueError) as e:
        print("ERROR: %s: %s" % (path, e))
        return 1
    if "—" in raw:
        W("the file contains an em dash; Tikiri copy never uses one")
    if not isinstance(root, dict):
        E("the top level is not an object")
    if root.get("schemaVersion") != SCHEMA:
        E("schemaVersion is %r, the apps only read %d (they refuse the whole file)" % (root.get("schemaVersion"), SCHEMA))
    if day(root.get("updated")) is None:
        W("updated is missing or not YYYY-MM-DD (the apps ignore it, you will miss it)")
    slots = root.get("slots")
    if not isinstance(slots, list):
        E("slots is missing or not a list")
        slots = []
    ids = set()
    today = date.today()
    live = 0
    for i, s in enumerate(slots):
        where = "slot %d" % (i + 1)
        if not isinstance(s, dict):
            E("%s is not an object (dropped)" % where)
            continue
        sid = s.get("id")
        where = "slot %r" % (sid if isinstance(sid, str) else i + 1)
        for key, kind in (("id", str), ("kind", str), ("enabled", bool), ("title", str), ("subtitle", str)):
            if not isinstance(s.get(key), kind):
                E("%s: %s is missing or not a %s (the apps drop the slot)" % (where, key, kind.__name__))
        if isinstance(sid, str):
            if sid in ids:
                E("%s: duplicate id (the hub keys blocks by id)" % where)
            ids.add(sid)
        if s.get("kind") not in KINDS:
            E("%s: kind %r is not house or partner (dropped)" % (where, s.get("kind")))
        for key in sorted(set(s) - KNOWN):
            W("%s: unknown field %r is ignored" % (where, key))
        for key in ("tag", "button", "art", "tone", "words", "minAppVersion", "start", "end"):
            if key in s and not isinstance(s[key], str):
                W("%s: %s is not a string, the apps read it as missing" % (where, key))
        if "tone" in s and s["tone"] not in TONES:
            W("%s: tone %r is not a hub tone, the apps use peach" % (where, s["tone"]))
        if "words" in s and s["words"] not in ("light", "dark"):
            W("%s: words %r is not light or dark, the apps use the tone's ink" % (where, s["words"]))
        if "placement" in s and s["placement"] not in PLACEMENTS:
            W("%s: placement %r is unknown, the apps put it at the end" % (where, s["placement"]))
        for key, allowed in (("modes", MODES), ("platforms", PLATFORMS)):
            if key in s:
                if not isinstance(s[key], list) or not all(isinstance(v, str) for v in s[key]):
                    W("%s: %s is not a list of strings, read as 'all'" % (where, key))
                elif not set(s[key]) & allowed:
                    W("%s: %s %r matches nothing, the slot never shows" % (where, key, s[key]))
                else:
                    for v in set(s[key]) - allowed:
                        W("%s: %s value %r is unknown" % (where, key, v))
        end = day(s.get("end"))
        if "end" not in s:
            E("%s: no end date, the slot never shows (every slot needs one)" % where)
        elif end is None:
            E("%s: end %r is not YYYY-MM-DD, the slot never shows" % (where, s["end"]))
        start = None
        if "start" in s:
            start = day(s["start"])
            if start is None:
                E("%s: start %r is not YYYY-MM-DD, the slot never shows" % (where, s["start"]))
        if start and end and start > end:
            E("%s: start is after end, the slot never shows" % where)
        if end and end < today:
            W("%s: end %s is in the past, the slot never shows" % (where, s["end"]))
        if "minAppVersion" in s and isinstance(s["minAppVersion"], str) and not VERSION.match(s["minAppVersion"]):
            W("%s: minAppVersion %r is not like 2.0 or 2.0.1" % (where, s["minAppVersion"]))
        links = s.get("links")
        if links is not None:
            if not isinstance(links, dict):
                W("%s: links is not an object, read as no links" % where)
            else:
                for platform, url in links.items():
                    if platform not in PLATFORMS:
                        W("%s: links.%s is not a platform the apps know" % (where, platform))
                    if not isinstance(url, str) or not url.startswith("https://"):
                        W("%s: links.%s is not an https URL, the apps drop it" % (where, platform))
        sheet = s.get("sheet")
        if sheet is not None:
            if not isinstance(sheet, dict) or not isinstance(sheet.get("headline"), str):
                W("%s: sheet has no headline string, read as no sheet (the button sits on the card)" % where)
            else:
                body = sheet.get("body", [])
                if not isinstance(body, list) or not all(isinstance(p, str) for p in body):
                    W("%s: sheet.body is not a list of strings, read as empty" % where)
                for key in sorted(set(sheet) - {"headline", "photo", "intro", "body"}):
                    W("%s: sheet field %r is ignored" % (where, key))
            if s.get("button") and not (links and any(isinstance(u, str) and u.startswith("https://") for u in links.values())):
                W("%s: the sheet has a button but no https link to open" % where)
        if s.get("enabled") is True and end and (start is None or start <= today) and end >= today:
            live += 1
    for w in warnings:
        print("warning: " + w)
    for e in errors:
        print("ERROR: " + e)
    print("%s: %d slot%s, %d live today, %d error%s, %d warning%s" % (
        os.path.relpath(path), len(slots), "" if len(slots) == 1 else "s", live,
        len(errors), "" if len(errors) == 1 else "s", len(warnings), "" if len(warnings) == 1 else "s"))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
