from decimal import Decimal


def format_pi_string(pi_val: Decimal, n_digits: int) -> str:
    s = str(pi_val)
    if "." in s:
        a, b = s.split(".", 1)
        b = (b + ("0" * (n_digits - len(b))))[:n_digits]
        return a + "." + b
    else:
        return s + "." + ("0" * n_digits)
