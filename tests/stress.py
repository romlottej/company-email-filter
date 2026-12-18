"""How many invented personal addresses get through? Run: python3 tests/stress.py

Joins random first names and surnames. "Rare" surnames are not in this repository: they are downloaded from the
US Census Bureau (13 MB), to see what happens with names the filter has never seen.
"""
import csv
import io
import random
import sys
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from company_email_filter import HU, SURNAME, check, read  # noqa: E402

URL = "https://www2.census.gov/topics/genealogy/2010surnames/names.zip"
FORMS = {
    "anna.smith": lambda a, b: f"{a}.{b}",
    "annasmith": lambda a, b: a + b,
    "asmith": lambda a, b: a[0] + b,
    "anna": lambda a, b: a,
    "smith": lambda a, b: b,
}
N = 3000

with urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=120) as r:
    table = zipfile.ZipFile(io.BytesIO(r.read())).open("Names_2010Census.csv")
rare = [row[0].lower() for row in csv.reader(io.TextIOWrapper(table)) if row[1].isdigit() and 10000 < int(row[1]) < 60000]
english = sorted(n for n in read("first_names_en.txt")[""] if len(n) > 2)
groups = (("English", english, sorted(SURNAME)), ("English, rare surname", english, rare),
          ("Hungarian", sorted(HU["first"]), sorted(HU["surname"])))

random.seed(5)
print(f"{'wrongly kept':34}{'NAME@company':>14}{'info@NAME':>12}")
for group, first, last in groups:
    for form, join in FORMS.items():
        names = [join(random.choice(first), random.choice(last)) for _ in range(N)]
        at_company = sum(check(f"{n}@northgate.example").keep for n in names)
        own_domain = sum(check(f"info@{n.replace('.', '')}.example").keep for n in names)
        print(f"{group:23}{form:11}{at_company / N:>14.1%}{own_domain / N:>12.1%}")
