"""Testes unitários da validação de valores monetários."""
import unittest
from decimal import Decimal

# A função é replicada aqui de forma isolada para permitir testar a regra
# sem inicializar Flask nem criar uma base de dados.
def money_to_cents(raw):
    try:
        value = Decimal(raw.replace(",", "."))
        if not value.is_finite() or value <= 0:
            raise ValueError
        if value != value.quantize(Decimal("0.01")):
            raise ValueError("Use no máximo duas casas decimais.")
        return int(value * 100)
    except Exception as exc:
        if isinstance(exc, ValueError) and str(exc):
            raise
        raise ValueError("Informe um valor válido maior que zero.")

class MoneyValidationTests(unittest.TestCase):
    def test_integer(self):
        self.assertEqual(money_to_cents("12"), 1200)
    def test_decimal_comma(self):
        self.assertEqual(money_to_cents("12,35"), 1235)
    def test_decimal_dot(self):
        self.assertEqual(money_to_cents("0.99"), 99)
    def test_reject_zero_and_negative(self):
        for value in ("0", "-1", "0,00"):
            with self.assertRaises(ValueError):
                money_to_cents(value)
    def test_reject_more_than_two_decimal_places(self):
        with self.assertRaises(ValueError):
            money_to_cents("1.234")
    def test_reject_invalid(self):
        for value in ("abc", "", "NaN", "Infinity"):
            with self.assertRaises(ValueError):
                money_to_cents(value)

if __name__ == "__main__":
    unittest.main()
