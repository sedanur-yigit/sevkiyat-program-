"""Betafence panel weight rules; dimensions in mm, factors in kg/m²."""
from decimal import Decimal, ROUND_HALF_UP

SINGLE_FACTORS = {'0400': Decimal('2.70'), '0450': Decimal('2.80'), '0500': Decimal('2.90')}
DOUBLE_FACTORS = {('0800', '0600'): Decimal('7.20'), ('0600', '0500'): Decimal('4.40')}


def panel_weight(product):
    parts = product['code'].strip().split('.')
    if len(parts) < 6 or not all(p.isdigit() for p in (parts[0], parts[1])):
        raise ValueError('Geçersiz panel ölçüsü: ' + product['code'])
    kind = product['type'].upper().strip()
    factor = DOUBLE_FACTORS.get(tuple(parts[4:6])) if 'DOUBLE' in kind else SINGLE_FACTORS.get(parts[4]) if 'SINGLE' in kind else None
    if factor is None or int(parts[0]) <= 0 or int(parts[1]) <= 0:
        raise ValueError('Ağırlık kuralı bulunamadı: ' + product['code'])
    return Decimal(parts[0]) * Decimal(parts[1]) * factor * Decimal(str(product['qty']).replace(',', '.')) / 1000000


def total_weight(products):
    total = sum((panel_weight(p) for p in products if p['group'] == 'panel'), Decimal(0))
    return (total / 10).quantize(Decimal('1'), rounding=ROUND_HALF_UP) * 10
