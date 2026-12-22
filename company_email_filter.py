#!/usr/bin/env python3
"""Keep only the email addresses that clearly belong to a company. Drop personal and unclear ones.

    python3 company_email_filter.py list.csv > kept.csv

    python3 company_email_filter.py list.csv --columns phone,city > kept.csv

The input is one address per line, or a CSV file with an "email" column and, if you have it, a "business" column.
Commas, semicolons and tabs all work. Other columns are left out unless you name them with --columns.
Dropped addresses are counted by reason and never written anywhere.
"""
import argparse
import csv
import io
import re
import sys
import unicodedata
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

DATA = Path(__file__).resolve().parent / "data"
ADDRESS = re.compile(r"[^\s@]+@[a-z0-9-]+(\.[a-z0-9-]+)+", re.I)
SOLE_TRADER = re.compile(r"\bsole (trader|proprietor)\b|\bfreelancer?\b|\be\.\s?v\.?(\s|$)|\bev\.?$|egyeni vallalkoz", re.I)
LEGAL_FORM = re.compile(r"\b(ltd|limited|llc|inc|plc|corp|gmbh|kft|bt|zrt|nyrt|kkt)\b\.?", re.I)


class Result(NamedTuple):
    keep: bool
    reason: str


def plain(text: str) -> str:
    """Lower case, without accents."""
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)).lower()


def read(name: str) -> dict[str, frozenset]:
    """A word list. Sections start with [name]; a file without sections has one, called ""."""
    found, section = {}, ""
    path = DATA / name
    for line in path.read_text(encoding="utf-8").splitlines() if path.exists() else []:
        if line.startswith("["):
            section = line.strip("[] ")
        elif not line.startswith("#"):
            found.setdefault(section, set()).update(line.split())
    return {k: frozenset(v) for k, v in found.items()}


WORDS, HU = read("words.txt"), read("names_hu.txt")
ROLE, BUSINESS, REGION, FREE = (WORDS[k] for k in ("role", "business", "region", "free"))
FIRST = (read("first_names_en.txt")[""] | HU["first"] | read("first_names_hu_full.txt").get("", frozenset())) - ROLE
SURNAME = (read("surnames_en.txt")[""] | HU["surname"]) - ROLE - BUSINESS


@lru_cache(maxsize=None)
def made_of(text: str, words: frozenset) -> bool:
    """True if the text can be cut up completely into these words: "salesteam", "infodesk"."""
    return not text or any(text.startswith(w) and made_of(text[len(w):], words) for w in words)


def is_role(local: str) -> bool:
    parts = [p for p in re.split(r"[^a-z]+", local) if p]
    return (any(made_of(p, ROLE) for p in parts)
            and all(p in REGION or made_of(p, ROLE) for p in parts))


def has_business_word(text: str) -> bool:
    words = re.split(r"[^a-z]+", text)
    return any(w in BUSINESS or w in ROLE for w in words) or any(
        len(b) >= 4 and (w.startswith(b) or w.endswith(b)) for w in words for b in BUSINESS | ROLE)


def person_like(text: str) -> bool:
    """Could this be somebody's name? Says yes when it is not sure."""
    if has_business_word(text):
        return False
    words = [w for w in re.split(r"[^a-z]+", text) if w]
    if any(len(w) >= 3 and w in FIRST for w in words):
        return True
    if len(words) == 2 and any(w in SURNAME for w in words) and min(map(len, words)) == 1:
        return True                                              # j.smith
    for w in words:
        if len(w) >= 5 and (w[1:] in SURNAME or w[:-1] in SURNAME or w[1:] in FIRST or w[:-1] in FIRST):
            return True                                          # jsmith, kovacsp
        for i in range(3, len(w) - 2):
            a, b = w[:i], w[i:]
            if a in FIRST and (b in SURNAME or len(a) >= 5) or b in FIRST and (a in SURNAME or len(b) >= 5):
                return True                                      # annasmith, kovacsanna
    return False


def matches(local: str, name: str) -> bool:
    a, b = re.sub(r"[^a-z0-9]", "", local), re.sub(r"[^a-z0-9]", "", name)
    return len(a) >= 4 and len(b) >= 4 and (a in b or b in a)


def check(email: str, business: str = "", free_domains: frozenset = FREE) -> Result:
    """Decide from the address and the business name alone. Nothing is looked up anywhere."""
    email = email.strip()
    if not ADDRESS.fullmatch(email):
        return Result(False, "not an email address")
    local, domain = plain(email).split("@")
    business = plain(business)
    if SOLE_TRADER.search(business):
        return Result(False, "sole trader, so the data is about a person")
    company = LEGAL_FORM.sub(" ", business).strip()
    free = domain in free_domains
    site = "" if free else domain.split(".")[-2]

    if not is_role(local) and person_like(local):
        return Result(False, "looks like a person's name")
    if site and person_like(site):
        return Result(False, "the domain looks like a person's name")
    if company and person_like(company) and not LEGAL_FORM.search(business):
        return Result(False, "the business is named after a person")
    if is_role(local) and not free:
        return Result(True, "role address on a company domain")
    if matches(local, site):
        return Result(True, "the company's own name")
    if matches(local, company):
        return Result(True, "built from the business name")
    return Result(False, "unclear")


COLUMNS = {"email": "email", "emailcim": "email", "emailaddress": "email",
           "business": "business", "company": "business", "ceg": "business", "cegnev": "business"}


def decode(data: bytes) -> str:
    """Excel saves "CSV" in the Windows alphabet of Central Europe on a Hungarian computer, and "CSV UTF-8" as UTF-8."""
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1250", errors="replace")


def column(name: str) -> str:
    """"email" or "business" for a heading that means one of them, else ""."""
    return COLUMNS.get(re.sub(r"[^a-z]", "", plain(name)), "")


def find_delimiter(text: str) -> str:
    """What separates the columns, or "" for a plain list of addresses."""
    first = text.lstrip().partition("\n")[0]
    return next((d for d in ",;\t" if "email" in map(column, next(csv.reader([first], delimiter=d), []))), "")


def rows(file):
    """Yields (email, business, the whole row)."""
    text = file.read().lstrip()
    delimiter = find_delimiter(text)
    if not delimiter:
        for line in filter(str.strip, text.splitlines()):
            yield line, "", {}
        return
    table = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter)
    header = [c.strip().lower() for c in next(table)]
    meaning = [column(c) for c in header]
    for cells in table:
        if any(c.strip() for c in cells):
            cells += [""] * (len(header) - len(cells))
            business = cells[meaning.index("business")] if "business" in meaning else ""
            yield cells[meaning.index("email")], business, dict(zip(header, cells))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", nargs="?", type=argparse.FileType("rb"), default=sys.stdin.buffer)
    ap.add_argument("--columns", default="", help="other columns to keep, separated by commas. They are copied without a check")
    args = ap.parse_args()
    extra = [c.strip().lower() for c in args.columns.split(",") if c.strip()]
    text = decode(args.file.read())
    table = list(rows(io.StringIO(text)))
    known = list(table[0][2]) if table else []
    if unknown := [c for c in extra if table and c not in known]:
        ap.error(f"no such column: {', '.join(unknown)}")
    out, dropped, kept = csv.writer(sys.stdout, delimiter=find_delimiter(text) or ",", lineterminator="\n"), Counter(), 0
    out.writerow(["email", "business", *extra, "reason"])
    for email, business, row in table:
        result = check(email, business)
        if result.keep:
            kept += 1
            out.writerow([email.strip(), business, *(row[c] for c in extra), result.reason])
        else:
            dropped[result.reason] += 1
    print(f"kept {kept}, dropped {sum(dropped.values())}", file=sys.stderr)
    for reason, n in dropped.most_common():
        print(f"  {n:>6}  {reason}", file=sys.stderr)
    left_out = [c for c in known if c and c not in extra and not column(c)]
    if left_out:
        print(f"columns left out: {', '.join(left_out)} (--columns keeps them)", file=sys.stderr)


if __name__ == "__main__":
    main()
