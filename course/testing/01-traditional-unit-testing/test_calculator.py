
import unittest
from calculator import Calculator

class TestCalculator(unittest.TestCase):

    def setUp(self):
        # Create Calculator instance before each test
        self.calculator = Calculator()

    def test_calculate_discount(self):
        result = self.calculator.calculate_discount(1000, 10)
        self.assertEqual(result, 900.0)

    def test_calculate_discount_zero_percent(self):
        result = self.calculator.calculate_discount(1000, 0)
        self.assertEqual(result, 1000.0)

    def test_calculate_discount_full_percent(self):
        result = self.calculator.calculate_discount(1000, 100)
        self.assertEqual(result, 0.0)

    def test_calculate_avg(self):
        result = self.calculator.calculate_avg([10, 20, 30])
        self.assertEqual(result, 20)

    def test_calculate_avg_with_float(self):
        result = self.calculator.calculate_avg([0.1, 0.2])
        self.assertAlmostEqual(result, 0.15)

    def test_calculate_avg_empty_list(self):
        with self.assertRaises(ValueError):
            self.calculator.calculate_avg([])

if __name__ == "__main__":
    unittest.main()
