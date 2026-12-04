"""Aggregate daily KIZILKAN quantities by height and wire variant."""
from decimal import Decimal, InvalidOperation
import unicodedata

HEIGHTS = tuple(str(n) for n in range(630, 2431, 200))
VARIANTS = {('0600', '0500'): '6x5x6', ('0800', '0600'): '8x6x8'}


def is_kizilkan(name):
    normalized = unicodedata.normalize('NFKD', name.upper().replace('ı', 'I'))
    return 'KIZILKAN' in ''.join(c for c in normalized if not unicodedata.combining(c))


def calculate(customers):
    totals = {label: [0] * len(HEIGHTS) for label in VARIANTS.values()}
    for customer in customers:
        if not is_kizilkan(customer.get('name', '')):
            continue
        for product in customer.get('products', []):
            parts = product.get('code', '').strip().split('.')
            if len(parts) < 6 or not parts[0].isdigit():
                continue
            height = str(int(parts[0]))
            label = VARIANTS.get(tuple(parts[4:6]))
            if label is None or height not in HEIGHTS:
                continue
            try:
                quantity = Decimal(str(product.get('qty', '')).replace(',', '.'))
                if quantity.is_finite() and quantity > 0 and quantity == quantity.to_integral_value():
                    totals[label][HEIGHTS.index(height)] += int(quantity)
            except (InvalidOperation, ValueError):
                continue
    return [{'label': label, 'values': values} for label, values in totals.items()]
