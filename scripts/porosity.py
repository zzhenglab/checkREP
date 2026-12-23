from pathlib import Path
import re
from xml.etree import ElementTree as ET


def compare(path):
    body = ET.parse(path).find('body')
    text = ''.join(body.find('p').itertext())
    found = re.findall(r'([0-9]+[.][0-9]+) cm3 g−1 for (UiO-66(?:-CH3|-NH2)?)', text)
    prose = {name: float(v) for v, name in found}
    if len(found) != 3 or len(prose) != 3:
        raise ValueError('Expected one prose value per unloaded framework')
    table = body.find(".//table-wrap[@id='tab1']/table")
    headers = [''.join(c.itertext()) for c in table.find('thead/tr')]
    if headers[1:3] != ['BET surface area (m2 g−1)', 'Pore volume (cm3 g−1)']:
        raise ValueError('Check the table quantities and units')
    values = {}
    for row in table.findall('tbody/tr'):
        name, area, volume, _ = [''.join(c.itertext()).strip() for c in row]
        if name in prose:
            if name in values or not float(area) > 0:
                raise ValueError('Ambiguous assignment or invalid area')
            values[name] = (float(volume), prose[name], float(area))
    if values.keys() != prose.keys():
        raise ValueError('Incomplete sample match')
    return values


def leaders(values, column):
    scores = {k: 1000 * v[column] / v[2] for k, v in values.items()}
    return [k for k in scores if scores[k] == max(scores.values())]


if __name__ == '__main__':
    data = compare(Path(__file__).resolve().parents[1] / 'demo/UiO66/article.xml')
    print('Pore volume (cm3/g)    Table 1    Text')
    for name, (v, w, _) in data.items():
        print(f"{name:<23}{v:6.2f}  {w:6.2f}   {'match' if v == w else 'conflict'}")
    for i, label in enumerate(('Table 1', 'Text')):
        print(f"Highest pore volume per BET area ({label}): {', '.join(leaders(data, i))}")
    if any(v != w for v, w, _ in data.values()):
        print('Assignment unresolved. Check sample-linked sorption records.')
