from pathlib import Path
import argparse
import csv
from decimal import Decimal
from xml.etree import ElementTree as ET

data = Path(__file__).resolve().parents[1] / 'demo' / 'Lam'


def check(filename):
    with Path(filename).open(encoding='utf-8-sig', newline='') as stream:
        records = list(csv.DictReader(stream))
    entries = {}
    for tr in ET.parse(data / 'protected.xml').findall('.//tbody/tr'):
        row = [''.join(cell.itertext()).strip() for cell in tr]
        entries[row[0].rstrip('.')] = row
    grouped = {}
    for item in records:
        source = item['source']
        key = item['oxidant'], int(item['temperature_C'])
        pair = Decimal(item['yield_pct']), Decimal(item['ee_pct'])
        if not 0 <= pair[0] <= 100 or not -100 <= pair[1] <= 100:
            raise ValueError('Check the percentage units.')
        if source == 'Table 1':
            row = entries[item['entry']]
            temperature = row[2].split(',')[-1].strip().replace('–','-').removesuffix('°C').strip()
            if (row[1], int(temperature)) != key or tuple(Decimal(v.rstrip('%')) for v in row[3:5]) != pair:
                raise ValueError('The main-table transcription differs from its source.')
        if source not in ('Table 1', 'SI S10') or source in grouped.setdefault(key, {}):
            raise ValueError('Unexpected source or ambiguous match. Check the sample identifiers.')
        grouped[key][source] = pair, item['batch_id'].strip()
    if not grouped:
        raise ValueError('No comparisons supplied.')
    result = {}
    for key, sources in grouped.items():
        if len(sources) != 2:
            raise ValueError('The second source is missing.')
        (a, i), (b, j) = sources['Table 1'], sources['SI S10']
        values = 'match' if a == b else 'differ'
        batch = 'not established' if not (i and j) else 'identifiers agree' if i == j else 'identifiers differ'
        result[key] = values, batch
        print(f'{key[0]} {key[1]:+d} °C | yield and ee {values} | batch identity: {batch}')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Check the two DIAD comparisons in the oxidation study.')
    parser.add_argument('file', nargs='?', default=data / 'comparison.csv')
    check(parser.parse_args().file)
