"""Persistent, editable dropdown catalogs; historical records remain untouched."""
import json


def initialize(connection, sample_path):
    connection.execute('CREATE TABLE IF NOT EXISTS catalog (kind TEXT, name TEXT, active INTEGER NOT NULL DEFAULT 1, PRIMARY KEY(kind,name))')
    sample = json.loads(sample_path.read_text(encoding='utf-8'))
    records = [sample] + [json.loads(row[0]) for row in connection.execute('SELECT body FROM days')]
    entries = [('customers', name) for name in ('BETAFENCE', 'SELINUS METAL', 'KIZILKAN')]
    for record in records:
        for customer in record.get('customers', []):
            entries.append(('customers', customer['name']))
            entries.extend(('products', p['type']) for p in customer['products'])
    connection.executemany('INSERT OR IGNORE INTO catalog(kind,name) VALUES (?,?)', entries)


def read(connection):
    return {kind: [row[0] for row in connection.execute('SELECT name FROM catalog WHERE kind=? AND active=1 ORDER BY name COLLATE NOCASE', (kind,))] for kind in ('customers', 'products')}


def update(connection, kind, name, active):
    if kind not in ('customers', 'products') or not isinstance(name, str) or not name.strip() or len(name) > 200 or not isinstance(active, bool):
        raise ValueError('Geçersiz liste kaydı')
    name = name.strip()
    connection.execute('INSERT INTO catalog(kind,name,active) VALUES(?,?,?) ON CONFLICT(kind,name) DO UPDATE SET active=excluded.active', (kind,name,int(active)))
    return read(connection)
