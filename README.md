# company-email-filter

Takes a list of email addresses and keeps only the ones that clearly belong to a company. Addresses that look personal are dropped, and so is everything it is not sure about.

Data protection law starts with collecting less (in the GDPR, "data minimisation", Article 5). A personal address you never stored cannot leak, and you never have to delete it later. This is a small tool for that step.

    $ python3 company_email_filter.py list.csv > kept.csv
    kept 2, dropped 3
           1  looks like a person's name
           1  sole trader, so the data is about a person
           1  unclear

| Address | Business | |
|---|---|---|
| `info@willowbakery.example` | Willow Bakery | kept: role address on a company domain |
| `willowbakery@freemail.example` | Willow Bakery | kept: built from the business name |
| `jsmith@northgate.example` | Northgate Ltd | dropped: looks like a person's name |
| `info@northgate.example` | Northgate (sole trader) | dropped: the data is about a person |
| `quiz2020@freemail.example` | Northgate Ltd | dropped: unclear |

## How it decides

It looks at the address and the business name, and at nothing else. It does not search the web, look people up or send anything.

An address stays only if there is a positive reason: a role such as `info` or `sales` on a company's domain, or the company's own name. English and Hungarian names and words are built in.

Dropped addresses are not printed or saved. You only get a count for each reason.

## What it gets wrong

`tests/stress.py` invents thousands of personal addresses and counts how many get through:

| Invented address | `NAME@company` | `info@NAME` |
|---|---|---|
| anna.smith, annasmith | 0.0% | 1% |
| asmith | 0.0% | 3% |
| anna.smith, with a rare surname | 0.0% | 14 to 16% |
| asmith, with a rare surname | 0.0% | 95% |
| only a surname | 0.0% | 71 to 88% |
| Hungarian first name and surname | 0.0% | 0.0% |

- **Names on a company domain** are caught almost every time, also when the name is not in the lists, because an unknown word counts as unclear.
- **Domains named after a person** are harder. `info@smith.example` may be a family or a company called Smith, and the filter cannot tell.
- **Names from other languages** are recognised only if they are in the US lists; the rest count as unclear.
- **It also drops real company addresses.** That is on purpose: a lost company address costs less than a stored personal one.

This is a filter, not legal advice, and using it does not make a project GDPR compliant. Company addresses have rules too, especially when you want to send advertising.

## Using it

Python 3.10 or newer, no other packages. The input is one address per line, or a CSV file with an `email` column and, if you have it, a `business` column. The business name makes the result better. Commas, semicolons (what Excel writes in much of Europe) and tabs all work.

Other columns are left out, because a "contact person" column would bring back the personal data you just filtered. Name the ones you want:

    python3 company_email_filter.py list.csv --columns phone,city > kept.csv

From Python:

    from company_email_filter import check
    check("jsmith@northgate.example", "Northgate Ltd")
    # Result(keep=False, reason="looks like a person's name")

For Hungarian lists, run `python3 fetch_hungarian_names.py` once. It downloads the official list of about 4,600 first names.

Your own words go into `data/words.txt`. Tests: `pip install pytest`, then `pytest`. Every address in the tests is invented.

## Sources

- English first names and surnames: US Census Bureau, 1990 and 2010, public domain.
- Hungarian first names: a short list written by hand. The full list comes from the HUN-REN Hungarian Research Centre for Linguistics. It states no licence, so it is downloaded instead of included.
- Idea, rules and testing: Bence Gregus. The code was written with Claude Code. MIT licence.
