#!/usr/bin/env python3
"""Check an Egyptian IBAN (ISO 13616) without a network.

Egypt: 29 characters. EG + 2 check digits + 25 digits of BBAN.

    EG kk bbbb ssss cccc cccc cccc cccc c
       ^^  ^^^^  ^^^^  ^^^^^^^^^^^^^^^^^^^
       |   |     |     account number, 17 digits
       |   |     branch code, 4 digits
       |   bank code, 4 digits
       check digits

The layout comes from the IBAN register (see README.md). Nothing here talks to a
bank: it reads the string, it does not know whether an account exists.
"""

import argparse
import csv
import sys

LENGTH = 29
BANK = 4
BRANCH = 4
ACCOUNT = 17

ARABIC_INDIC = "٠١٢٣٤٥٦٧٨٩"
EXTENDED_ARABIC_INDIC = "۰۱۲۳۴۵۶۷۸۹"


def clean(raw):
    """One canonical spelling: Latin digits, no spaces or dashes, upper case."""
    text = raw.strip()
    for index, digit in enumerate(ARABIC_INDIC):
        text = text.replace(digit, str(index))
    for index, digit in enumerate(EXTENDED_ARABIC_INDIC):
        text = text.replace(digit, str(index))
    for junk in (" ", "\u00a0", "-", "\u2010", "\u2011", "."):
        text = text.replace(junk, "")
    return text.upper()


def mod97(text):
    """The ISO 7064 MOD-97-10 remainder. For a whole IBAN, 1 means the check digits are right."""
    moved = text[4:] + text[:4]
    number = "".join(str(int(character, 36)) for character in moved)
    return int(number) % 97


def check_digits(bban):
    """The two check digits that belong to a 25-digit Egyptian BBAN."""
    return "%02d" % (98 - mod97("EG00" + bban))


def split(iban):
    """The three parts of the BBAN, in the order the register lists them."""
    body = iban[4:]
    return {
        "bank": body[:BANK],
        "branch": body[BANK:BANK + BRANCH],
        "account": body[BANK + BRANCH:],
    }


def validate(raw):
    """Return (ok, problems, parts). parts is None when the shape is wrong."""
    iban = clean(raw)
    if not iban:
        return False, ["empty"], None

    problems = []
    if len(iban) != LENGTH:
        problems.append("length is %d characters, an Egyptian IBAN has %d" % (len(iban), LENGTH))
    if not iban[:2].isalpha():
        problems.append("the first two characters must be the country letters, got %r" % iban[:2])
    elif iban[:2] != "EG":
        problems.append("country code is %s, not EG" % iban[:2])
    if len(iban) > 3 and not iban[2:4].isdigit():
        problems.append("characters 3 and 4 must be the two check digits, got %r" % iban[2:4])
    if len(iban) > 4 and not iban[4:].isdigit():
        problems.append("everything after the check digits must be digits")
    if problems:
        return False, problems, None

    remainder = mod97(iban)
    if remainder != 1:
        return False, ["check digits fail: mod 97 is %d, it must be 1" % remainder], split(iban)
    return True, [], split(iban)


def build(bank, branch, account):
    """The full IBAN for a bank code, a branch code and a 17-digit account number."""
    parts = (("bank", bank, BANK), ("branch", branch, BRANCH), ("account", account, ACCOUNT))
    for label, value, size in parts:
        if len(value) != size or not value.isdigit():
            raise ValueError("%s must be %d digits, got %r" % (label, size, value))
    bban = bank + branch + account
    return "EG" + check_digits(bban) + bban


def describe(raw):
    """Two or three lines a person can read, and whether the IBAN passed."""
    ok, problems, parts = validate(raw)
    lines = [clean(raw) or "(empty)"]
    if ok:
        lines.append("  ok: 29 characters, country EG, check digits pass")
        lines.append("  bank %s  branch %s  account %s"
                     % (parts["bank"], parts["branch"], parts["account"]))
    else:
        for problem in problems:
            lines.append("  not ok: " + problem)
    return ok, "\n".join(lines)


def from_csv(path, column):
    """Check every row of one column. Returns the number of rows that failed."""
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if column not in (reader.fieldnames or []):
            raise SystemExit("%s has no column %r. Columns: %s"
                             % (path, column, ", ".join(reader.fieldnames or [])))
        rows = list(reader)

    failures = 0
    for number, row in enumerate(rows, start=2):
        ok, text = describe(row[column])
        if not ok:
            failures += 1
            print("row %d: %s" % (number, text.replace("\n", "\n       ")))
    print("%d rows, %d invalid" % (len(rows), failures))
    return failures


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check an Egyptian IBAN.")
    parser.add_argument("iban", nargs="*", help="one or more IBANs to check")
    parser.add_argument("--csv", help="check a whole CSV file instead")
    parser.add_argument("--column", default="iban", help="column to read with --csv (default: iban)")
    parser.add_argument("--build", nargs=3, metavar=("BANK", "BRANCH", "ACCOUNT"),
                        help="build the IBAN for these parts")
    args = parser.parse_args(argv)

    if args.build:
        print(build(*args.build))
        return 0

    if args.csv:
        return 1 if from_csv(args.csv, args.column) else 0

    if not args.iban:
        parser.error("give at least one IBAN, or --csv, or --build")

    failed = 0
    for raw in args.iban:
        ok, text = describe(raw)
        print(text)
        if not ok:
            failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
