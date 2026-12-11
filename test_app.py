import unittest

from app import calculate_totals


class CalculateTotalsTests(unittest.TestCase):
    def test_base_discount_and_delivery(self):
        cart = [{"base_price": 5000, "addons_price": 500, "quantity": 2}]
        totals = calculate_totals(cart, "Доставка курьером", "")
        self.assertEqual(totals["dishes"], 10000)
        self.assertEqual(totals["addons"], 1000)
        self.assertEqual(totals["discount"], 550)
        self.assertEqual(totals["delivery"], 1000)
        self.assertEqual(totals["total"], 11450)

    def test_promo_and_ten_percent_discount(self):
        cart = [{"base_price": 10000, "addons_price": 0, "quantity": 2}]
        totals = calculate_totals(cart, "Самовывоз", "student")
        self.assertEqual(totals["discount"], 2000)
        self.assertEqual(totals["promo_discount"], 1000)
        self.assertEqual(totals["total"], 17000)

    def test_invalid_promo_is_ignored(self):
        cart = [{"base_price": 1000, "addons_price": 0, "quantity": 1}]
        totals = calculate_totals(cart, "Самовывоз", "wrong")
        self.assertFalse(totals["promo_valid"])
        self.assertEqual(totals["promo_discount"], 0)


if __name__ == "__main__":
    unittest.main()
