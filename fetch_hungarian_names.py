#!/usr/bin/env python3
"""Download the official list of Hungarian first names into data/first_names_hu_full.txt.

It is published by the HUN-REN Hungarian Research Centre for Linguistics. The files state no licence,
so this repository does not include them.
"""
import urllib.request

from company_email_filter import DATA, plain

URLS = ("https://file.nytud.hu/osszesffi.txt", "https://file.nytud.hu/osszesnoi.txt")

names = set()
for url in URLS:
    with urllib.request.urlopen(url, timeout=60) as r:
        raw = r.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("iso-8859-2")
    names |= {plain(line.strip()) for line in text.splitlines()[1:] if line.strip().isalpha()}
if len(names) < 2000:
    raise SystemExit(f"only {len(names)} names found, the files may have changed")
(DATA / "first_names_hu_full.txt").write_text("\n".join(sorted(names)) + "\n", encoding="utf-8")
print(f"{len(names)} names saved")
