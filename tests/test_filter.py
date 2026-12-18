import io
import subprocess
import sys
from pathlib import Path

import pytest

from company_email_filter import check, rows

# Every address is invented. The .example domains are reserved and cannot belong to anyone.
FREE = frozenset({"freemail.example"})

KEEP = [
    ("info@willowbakery.example", ""),
    ("sales.uk@northgate.example", ""),
    ("customerservice@northgate.example", ""),
    ("salesteam2@northgate.example", ""),
    ("ugyfelszolgalat@sarokbolt.example", ""),
    ("Info@WillowBakery.example", "Willow Bakery Ltd"),
    ("willowbakery@willowbakery.example", ""),
    ("willowbakery@freemail.example", "Willow Bakery"),
    ("annapizza@freemail.example", "Anna Pizza"),
    ("kovacspekseg@freemail.example", "Kovács Pékség Kft."),
    ("info@smithplumbing.example", "Smith Plumbing"),
]
DROP = [
    ("john@northgate.example", ""),
    ("john.smith@northgate.example", ""),
    ("jsmith@northgate.example", ""),
    ("j.smith@northgate.example", ""),
    ("smithj@northgate.example", ""),
    ("annasmith@northgate.example", ""),
    ("emily2@freemail.example", ""),
    ("kovacs.anna@sarokbolt.example", ""),
    ("kovacsanna@freemail.example", "Sarokbolt"),
    ("pkalman@sarokbolt.example", ""),
    ("zsófia@sarokbolt.example", ""),
    ("info@johnsmith.example", ""),
    ("info@annakovacs.example", ""),
    ("janedoe@freemail.example", "Jane Doe"),
    ("info@northgate.example", "Northgate (sole trader)"),
    ("info@sarokbolt.example", "Sarokbolt e.v."),
    ("sunflower77@freemail.example", ""),
    ("info@freemail.example", ""),
    ("xqz@northgate.example", ""),
    ("not an address", ""),
    ("", ""),
]


@pytest.mark.parametrize("email,business", KEEP)
def test_clear_company_addresses_stay(email, business):
    assert check(email, business, FREE).keep, check(email, business, FREE).reason


@pytest.mark.parametrize("email,business", DROP)
def test_personal_and_unclear_addresses_go(email, business):
    assert not check(email, business, FREE).keep, check(email, business, FREE).reason


def test_reads_plain_lists_and_csv():
    assert list(rows(io.StringIO("a@b.example\n\nc@d.example\n"))) == [("a@b.example", ""), ("c@d.example", "")]
    assert list(rows(io.StringIO("Business,Email\nNorthgate,info@n.example\n"))) == [("info@n.example", "Northgate")]


def test_dropped_addresses_never_appear_in_the_output():
    run = subprocess.run([sys.executable, Path(__file__).parents[1] / "company_email_filter.py"], text=True,
                         capture_output=True, check=True, input="info@northgate.example\njohn.smith@northgate.example\n")
    assert "info@northgate.example" in run.stdout
    assert "john" not in run.stdout + run.stderr
    assert "kept 1, dropped 1" in run.stderr
