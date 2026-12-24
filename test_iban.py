import unittest

import iban

# The example published in the IBAN register for Egypt (see README.md).
EXAMPLE = "EG800002000156789012345180002"


class Cleaning(unittest.TestCase):
    def test_spaces_are_removed(self):
        self.assertEqual(iban.clean("EG80 0002 0001 5678 9012 3451 8000 2"), EXAMPLE)

    def test_dashes_and_dots_are_removed(self):
        self.assertEqual(iban.clean("EG80-0002-0001.5678-9012-3451-8000-2"), EXAMPLE)

    def test_lower_case_becomes_upper(self):
        self.assertEqual(iban.clean(EXAMPLE.lower()), EXAMPLE)

    def test_arabic_indic_digits_become_latin(self):
        arabic = "".join(iban.ARABIC_INDIC[int(c)] if c.isdigit() else c for c in EXAMPLE)
        self.assertEqual(iban.clean(arabic), EXAMPLE)


class Validating(unittest.TestCase):
    def test_published_example_passes(self):
        ok, problems, parts = iban.validate(EXAMPLE)
        self.assertTrue(ok, problems)
        self.assertEqual(problems, [])

    def test_parts_are_the_bank_branch_and_account(self):
        ok, _, parts = iban.validate(EXAMPLE)
        self.assertTrue(ok)
        self.assertEqual(parts["bank"], "0002")
        self.assertEqual(parts["branch"], "0001")
        self.assertEqual(parts["account"], "56789012345180002")

    def test_spaced_input_passes(self):
        ok, _, _ = iban.validate("EG80 0002 0001 5678 9012 3451 8000 2")
        self.assertTrue(ok)

    def test_short_input_is_rejected_with_a_length_reason(self):
        ok, problems, parts = iban.validate(EXAMPLE[:-1])
        self.assertFalse(ok)
        self.assertIsNone(parts)
        self.assertIn("length is 28 characters", problems[0])

    def test_another_country_is_rejected(self):
        ok, problems, _ = iban.validate("SA0380000000608010167519")
        self.assertFalse(ok)
        self.assertTrue(any("not EG" in problem for problem in problems))

    def test_one_wrong_digit_fails_the_check(self):
        broken = EXAMPLE[:-1] + ("3" if EXAMPLE[-1] != "3" else "4")
        ok, problems, _ = iban.validate(broken)
        self.assertFalse(ok)
        self.assertIn("check digits fail", problems[0])

    def test_two_swapped_digits_fail_the_check(self):
        broken = EXAMPLE[:10] + EXAMPLE[11] + EXAMPLE[10] + EXAMPLE[12:]
        self.assertNotEqual(broken, EXAMPLE)
        ok, _, _ = iban.validate(broken)
        self.assertFalse(ok)

    def test_letters_in_the_body_are_rejected(self):
        ok, problems, _ = iban.validate(EXAMPLE[:-1] + "A")
        self.assertFalse(ok)
        self.assertTrue(any("must be digits" in problem for problem in problems))

    def test_empty_input_is_rejected(self):
        ok, problems, _ = iban.validate("   ")
        self.assertFalse(ok)
        self.assertEqual(problems, ["empty"])


class Building(unittest.TestCase):
    def test_building_the_published_parts_gives_the_published_iban(self):
        self.assertEqual(iban.build("0002", "0001", "56789012345180002"), EXAMPLE)

    def test_a_built_iban_validates(self):
        built = iban.build("0010", "0007", "12345678901234567")
        ok, problems, _ = iban.validate(built)
        self.assertTrue(ok, problems)

    def test_a_short_account_is_refused(self):
        with self.assertRaises(ValueError):
            iban.build("0002", "0001", "12345")

    def test_a_letter_in_the_bank_code_is_refused(self):
        with self.assertRaises(ValueError):
            iban.build("00A2", "0001", "56789012345180002")


class Describing(unittest.TestCase):
    def test_a_valid_iban_gets_three_lines(self):
        ok, text = iban.describe(EXAMPLE)
        self.assertTrue(ok)
        self.assertEqual(len(text.split("\n")), 3)

    def test_an_invalid_iban_says_why(self):
        ok, text = iban.describe(EXAMPLE[:-1] + "9")
        self.assertFalse(ok)
        self.assertIn("not ok", text)


if __name__ == "__main__":
    unittest.main()
