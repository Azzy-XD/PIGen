from decimal import Decimal, getcontext
from .common import format_pi_string


def machin_digits(n_digits: int, batch: int):
    extra = 10
    getcontext().prec = n_digits + extra

    def arctan(x: Decimal) -> Decimal:
        x2 = x * x
        term = x
        s = term
        n = 1
        while True:
            term *= -x2
            denom = 2 * n + 1
            add = term / denom
            s += add
            if abs(add) < Decimal(10) ** (-(n_digits + 2)):
                break
            n += 1
        return s

    pi = Decimal(4) * (Decimal(4) * arctan(Decimal(1) / Decimal(5)) - arctan(Decimal(1) / Decimal(239)))
    s = format_pi_string(pi, n_digits)
    for i in range(0, len(s), batch):
        yield s[i : i + batch]
