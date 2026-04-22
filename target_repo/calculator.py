def divide(a, b):
    if b == 0:
        return "Error: Division by zero is not allowed."
    return a / b

# Example usage
if __name__ == "__main__":
    x = 10
    y = 0
    result = divide(x, y)
    print(result)  # This will print error message instead of crashing
