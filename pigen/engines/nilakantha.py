from decimal import Decimal, getcontext
from .common import format_pi_string


def nilakantha_digits(n_digits: int, batch: int):
    extra = 10
    getcontext().prec = n_digits + extra
    pi = Decimal(3)
    emitted = 0
    k = 2
    sign = 1
    last_str = ""
    while True:
        term = Decimal(4) / (Decimal(k) * Decimal(k + 1) * Decimal(k + 2))
        if sign > 0:
            pi += term
        else:
            pi -= term
        sign *= -1
        k += 2
        s = format_pi_string(pi, n_digits)
        if s != last_str:
            new = s[emitted:]
            emitted = len(s)
            last_str = s
            for i in range(0, len(new), batch):
                yield new[i : i + batch]
        if emitted >= n_digits + 2:
            break
