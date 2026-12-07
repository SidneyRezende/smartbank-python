"""Testes da conversão de reais para centavos."""
import unittest

from app import money_to_cents


class MoneyValidationTests(unittest.TestCase):
    def test_integer(self):
        self.assertEqual(money_to_cents("12"), 1200)

    def test_decimal_comma(self):
        self.assertEqual(money_to_cents("12,35"), 1235)

    def test_decimal_dot(self):
        self.assertEqual(money_to_cents("0.99"), 99)

    def test_brazilian_thousands_format(self):
        self.assertEqual(money_to_cents("1.234,56"), 123456)

    def test_reject_zero_and_negative(self):
        for value in ("0", "-1", "0,00"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                money_to_cents(value)

    def test_reject_more_than_two_decimal_places(self):
        with self.assertRaises(ValueError):
            money_to_cents("1,234")

    def test_reject_invalid(self):
        for value in ("abc", "", "NaN", "Infinity", "1.2.3", "1.2,3"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                money_to_cents(value)


if __name__ == "__main__":
    unittest.main()
