
class Calculator:
    
    def calculate_discount(self, price, discount_percent):
        discount = price * discount_percent / 100
        final_price = price - discount
        return round(final_price, 2)

    def calculate_avg(self, numbers):
        if not numbers:
            raise ValueError("Numbers list cannot be empty")
        return sum(numbers) / len(numbers)

if __name__ == "__main__":
    calculator = Calculator()
    print(calculator.calculate_discount(10825, 2.25))
    print(calculator.calculate_avg([13, 67, 44, 6252,72525]))
