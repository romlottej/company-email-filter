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
    read = lambda text: [r[:2] for r in rows(io.StringIO(text))]
    assert read("a@b.example\n\nc@d.example\n") == [("a@b.example", ""), ("c@d.example", "")]
    assert read("Business,Email\nNorthgate,info@n.example\n") == [("info@n.example", "Northgate")]
    assert read("Cégnév;E-mail cím\nSarok, Bolt;info@n.example\n") == [("info@n.example", "Sarok, Bolt")]
    assert read("email\tbusiness\ninfo@n.example\tNorthgate\n") == [("info@n.example", "Northgate")]
    assert read('email,business\ninfo@n.example,"North\ngate"\nshort@n.example\n') == [("info@n.example", "North\ngate"), ("short@n.example", "")]


def run(data, *args):
    return subprocess.run([sys.executable, Path(__file__).parents[1] / "company_email_filter.py", *args], input=data, capture_output=True)


def test_a_file_from_hungarian_excel():
    p = run("Cég;Email;Telefon;Kapcsolattartó\r\nŐrségi Pékség;info@pekseg.example;+36 1 234;Kiss Anna\r\n".encode("cp1250"), "--columns", "telefon")
    assert p.stdout.decode().splitlines()[0] == "email;business;telefon;reason"
    assert p.stdout.decode().splitlines()[1].startswith("info@pekseg.example;Őrségi Pékség;+36 1 234;")
    assert "left out: kapcsolattartó" in p.stderr.decode() and b"Anna" not in p.stdout + p.stderr


def test_unknown_column_is_an_error():
    p = run(b"email,phone\ninfo@n.example,1\n", "--columns", "city")
    assert p.returncode == 2 and not p.stdout


def test_dropped_addresses_never_appear_in_the_output():
    run = subprocess.run([sys.executable, Path(__file__).parents[1] / "company_email_filter.py"], text=True,
                         capture_output=True, check=True, input="info@northgate.example\njohn.smith@northgate.example\n")
    assert "info@northgate.example" in run.stdout
    assert "john" not in run.stdout + run.stderr
    assert "kept 1, dropped 1" in run.stderr
