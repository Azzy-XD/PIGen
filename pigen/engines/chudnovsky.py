import math
from decimal import Decimal, getcontext
from .common import format_pi_string


def chudnovsky_digits(n_digits: int, batch: int):
    terms = max(1, (n_digits + 13) // 14)
    extra = 10
    getcontext().prec = n_digits + extra
    C = 426880 * Decimal(10005).sqrt()
    S = Decimal(0)
    for k in range(terms):
        num = Decimal(math.factorial(6 * k)) * (Decimal(13591409) + Decimal(545140134) * k)
        den = Decimal(math.factorial(3 * k)) * (Decimal(math.factorial(k)) ** 3) * (Decimal(-640320) ** (3 * k))
        S += num / den
    pi = C / S
    s = format_pi_string(pi, n_digits)
    for i in range(0, len(s), batch):
        yield s[i : i + batch]
