# egypt-iban

Check an Egyptian IBAN before you send it, so a mistyped digit does not turn into a bounced salary transfer.

```bash
python iban.py EG800002000156789012345180002
```

```
EG800002000156789012345180002
  ok: 29 characters, country EG, check digits pass
  bank 0002  branch 0001  account 56789012345180002
```

```bash
python iban.py EG800002000156789012345180003
```

```
EG800002000156789012345180003
  not ok: check digits fail: mod 97 is 28, it must be 1
```

## The problem

An IBAN is a bank account number with a checksum built into it. The last two digits after the country letters are not random: they are computed from the rest of the number, so a bank can reject a typo before any money moves. People do not do that arithmetic by hand, so a single wrong digit in a payroll sheet or a remittance form gets discovered days later, when the transfer comes back.

Egyptian IBANs also get written in ways that break naive comparisons: in groups of four with spaces (the international habit, which Egypt's own format does not use), with dashes, or with Arabic-Indic digits when the number was copied from an Arabic document.

## What it does

- **Cleans** an IBAN into one spelling: spaces, dashes and dots removed, Arabic-Indic and Extended Arabic-Indic digits turned into Latin digits, letters upper-cased.
- **Validates**: country `EG`, 29 characters, digits after the check digits, and the MOD-97 checksum.
- **Says why it failed**, in words: wrong length, wrong country, a letter where a digit belongs, or the checksum.
- **Splits** a passing IBAN into bank code, branch code and account number.
- **Builds** an IBAN from those three parts, computing the check digits, which is the reverse direction: given account details, what should the IBAN be?
- **Checks a whole CSV column** for a payroll or a survey export.

## The format, and where it comes from

| Part | Digits | Meaning |
|---|---|---|
| `EG` | 2 letters | country code |
| check digits | 2 | MOD-97 checksum |
| `bbbb` | 4 | national bank code |
| `ssss` | 4 | branch code |
| `cccc cccc cccc cccc c` | 17 | account number |

29 characters, 25 of them digits after `EG`. Sources, both read on 2026-12-24:

- The IBAN register's structure page at `https://www.iban.com/structure` lists Egypt as length 29 with the example `EG800002000156789012345180002`. That page also notes that Egypt is one of the few countries that does **not** group its IBAN in blocks of four.
- The Wikipedia article "International Bank Account Number" gives Egypt as `EGkk bbbb ssss cccc cccc cccc cccc c` with 25 digits of BBAN, `b` = national bank code, `s` = branch code, `c` = account number, which is the 4 + 4 + 17 split used here.

The checksum is ISO 7064 MOD-97-10: move the first four characters to the end, replace each letter with two digits (A=10 ... Z=35), read the result as one number, and take it modulo 97. A correct IBAN leaves 1.

## What it does not do

- It does not prove the account exists, belongs to the person named next to it, or is open. It checks the writing, not the bank.
- It does not name the bank from the bank code. Bank codes change and the register does not map them here, so guessing a bank name would be a claim the code cannot support.
- It does not convert between IBAN and the old Egyptian account numbers, because the mapping is the bank's business.

## Files

- `iban.py` - the tool, standard library only.
- `test_iban.py` - 19 tests, no network.
- `example-transfers.csv` - one published example plus the same number written badly and one mistyped; the rows are test data, not real accounts.

## Run the tests

```bash
python -m unittest -q test_iban
```
