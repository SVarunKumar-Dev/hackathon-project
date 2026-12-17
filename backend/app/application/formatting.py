from decimal import Decimal


def format_inr(amount: Decimal) -> str:
    """Rupee amount with Indian digit grouping, e.g. ₹24,50,000.50."""
    sign = "-" if amount < 0 else ""
    whole, frac = f"{abs(amount).quantize(Decimal('0.01')):.2f}".split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups: list[str] = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join([*groups, tail])
    return f"{sign}₹{whole}.{frac}"
