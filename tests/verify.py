from pathlib import Path
from collections import Counter
import csv
import json
import subprocess
import sys
import shutil
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'scripts'))
from paired import summarize
from examples import calculate, FOLDER, REFERENCE
import rescore, porosity


def rows(name):
    with (root / 'data' / (name + '.csv')).open(encoding='utf-8') as stream:
        return list(csv.DictReader(stream))


def run(folder, name, command, exit_code=0):
    output = Path(folder) / name
    script, *args = command
    result = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(root / 'scripts' / script), *args, '--out', str(output)],
                            cwd=root, capture_output=True, text=True, encoding='utf-8')
    if result.returncode != exit_code:
        raise RuntimeError(result.stdout + result.stderr)
    report = 'comparison.json' if name == 'oxidation' else 'report.json'
    return json.loads((output / report).read_text(encoding='utf-8'))


def examples():
    uio = porosity.compare(root / 'demo/UiO66/article.xml')
    assert porosity.leaders(uio, 0) == ['UiO-66-CH3']
    assert porosity.leaders(uio, 1) == ['UiO-66-NH2']
    assert sum(x != y for x, y, _ in uio.values()) == 2
    with TemporaryDirectory() as folder:
        cross = [sys.executable, '-B', '-X', 'utf8', 'scripts/crosscheck.py']
        log = subprocess.check_output(cross, cwd=root)
        assert b'-35' in log and log.count(b'not established') == 2
        assert b'ee match' in log and b'ee differ' in log
        raw = (root / 'demo/Lam/comparison.csv').read_text(encoding='utf-8-sig')
        test = Path(folder) / 'changed.csv'
        test.write_text(raw.replace('SI S10,2,DIAD,-35,78,91,', 'SI S10,2,DIAD,-35,77,91,'), encoding='utf-8')
        assert subprocess.check_output(cross + [str(test)], cwd=root).count(b'ee differ') == 2
        print('Main table and SI    one match, one difference, neither batch confirmed')
        missing = ['presubmit.py', 'demo/Missing']
        first = run(folder, 'missing', missing, 2)
        assert first['after']['state'] == 'unresolved'
        second = run(folder, 'restored', missing + ['--protected', 'demo/Protected/article.xml'])
        assert float(second['after']['calculation']['values']['1']['observed']) == 32.63
        print('Congo red    missing -> 32.63% restored')
        reaction = run(folder, 'oxidation', ['oxidation.py'])
        for key, entry, value in [('incomplete', '4', 49.14), ('restored', '6', 74.49)]:
            choice = reaction[key + '_selection']
            assert choice['leaders'] == [entry] and choice['maximum'] == value
        print('Oxidation    entry 4 -> entry 6')
        porous = run(folder, 'porous', ['presubmit.py', 'demo/UiO66'])
        assert porous['status'] == 'Conditional on stated source'
        values = porous['after']['calculation']['values']
        assert porous['after']['calculation']['maxima'] == ['UiO-66-CH3']
        a, b = values['UiO-66-CH3'], values['UiO-66-NH2']
        assert a['Z'] > b['Z'] and a['X']/b['Y'] > b['X']/a['Y']
        print('UiO-66       order reverses under the alternative assignment')
        sample = Path(folder) / 'molecules'
        shutil.copytree(root / 'demo/Molecules', sample)
        cmd = ['presubmit.py', str(sample), '--map', 'demo/molecule_map.json']
        good = run(folder, 'mapped', cmd)
        assert good['source_check']['received']['compared_values'] == 6
        assert not good['source_check']['released']['issues']
        records = sample / 'materials/records.csv'
        with records.open(encoding='utf-8-sig', newline='') as f:
            table = list(csv.reader(f))
        table[2][1], table[3][1] = table[3][1], table[2][1]
        with records.open('w', encoding='utf-8', newline='') as f:
            csv.writer(f).writerows(table)
        bad = run(folder, 'swapped', cmd, 2)
        assert bad['status'] == 'Unresolved' and not bad['changes']
        assert {x['sample'] for x in bad['source_check']['released']['issues']} == {'Benzene', 'Toluene'}
        print('Sample IDs   reordered records match, swapped measurements remain unresolved')


def paired_checks():
    n, missing, count, result = summarize()
    assert (n, missing, count) == (628, 9, 305)
    assert result == {'P': (29, 53, 25, 1), 'N': (44, 58, 19, 5), 'I': (53, 84, 34, 3),
                      'P+N': (21, 34, 14, 1), 'P+N+I': (20, 33, 14, 1)}
    print(f"Paired support: {result['P+N'][1]}/{count} ({result['P+N'][1]/count:.1%})")
    with TemporaryDirectory() as folder:
        for case, (target, tolerance, unit) in REFERENCE.items():
            source = FOLDER / (case + '.csv')
            value = calculate(case, source)
            assert abs(value - target) <= tolerance
            lines = source.read_text(encoding='utf-8').splitlines()
            path = Path(folder) / source.name
            path.write_text('\n'.join(lines[:1] + lines[:0:-1]), encoding='utf-8')
            assert calculate(case, path) == value
            changed = {'M10087': ('2.67', '6.67'), 'R30075': ('5.3', '6.3')}[case]
            path.write_text(path.read_text(encoding='utf-8').replace(*changed), encoding='utf-8')
            assert abs(calculate(case, path) - target) > tolerance
            print(f'{case} {value:.6f} {unit}, stable to row order and sensitive to changed input')


def total(group, key):
    return sum(int(r[key]) for r in group)


def repositories(screened):
    selected = rows('selected')
    links = rows('repositories')
    ids = {p['doi']: (p['pmcid'], p['paired']) for p in screened if p['assigned'] == '1'}
    assert len(selected) == len(ids) == 314
    assert {p['doi']: (p['pmcid'], p['paired']) for p in selected} == ids
    assert len({(r['doi'], r['repository'].lower()) for r in links}) == len(links) == 184
    projects = {r['repository'].lower() for r in links}
    assert len(projects) == 179 and all(u.startswith('https://github.com/') for u in projects)
    assert all(ids[r['doi']][0] == r['pmcid'] for r in links)
    assert Counter(r['source'] for r in links) == {'hyperlink': 173, 'plain text': 11}
    def papers(predicate):
        return {r['doi'] for r in links if predicate(r)}
    linked = papers(lambda r: True)
    assert len(linked) == 126 and sum(ids[i][1] == '1' for i in linked) == 123
    for p in selected:
        records = [r for r in links if r['doi'] == p['doi']]
        assert len(records) == int(p['github_projects'])
        assert sorted(r['repository'] for r in records) == sorted(filter(None, p['repositories'].split(' | ')))
        sources = {r['source'] for r in records}
        assert p['github'] == ('hyperlink' if 'hyperlink' in sources else 'plain text' if records else 'none found')
    code = papers(lambda r: r['role'] in ('code or model', 'both'))
    data = papers(lambda r: r['role'] in ('data', 'both'))
    assert [len(code), len(data), len(code & data)] == [106, 41, 30]
    assert len(papers(lambda r: r['http_status'] == '200')) == 120
    assert len(papers(lambda r: r['readme_status'] == '200')) == 109
    flags = ['availability_section', 'install_hint', 'run_hint', 'cites_doi']
    assert [len(papers(lambda r: r[k] == '1')) for k in flags] == [101, 66, 58, 27]
    assert len(papers(lambda r: r['install_hint'] == r['run_hint'] == '1')) == 43
    assert len(papers(lambda r: r['cites_doi'] == r['run_hint'] == '1')) == 19
    print('Selected', len(selected), 'with GitHub', len(linked), 'distinct projects', len(projects))


def comparisons():
    levels, fits, choices = (rows(k) for k in ('levels', 'refits', 'choices'))
    for data, size in ((levels, 100), (fits, 66), (choices, 120)):
        assert len({v['doi'] for v in data}) == len(data) == size
    assert total(levels, 'records') == 955
    supported = [total(levels, 'L' + str(i)) for i in range(1, 6)]
    assert supported == [94, 95, 97, 98, 98]
    print('Information levels', supported)
    assert total(fits, 'runs') == 1082
    disagreements = [v for v in fits if v['compatible'] == '0']
    assert (len(disagreements), total(disagreements, 'shared')) == (30, 24)
    print('Shared optimum despite numerical disagreement', total(disagreements, 'shared'), 'of', len(disagreements))
    assert total(choices, 'n') == 868
    assert Counter(v['exact_none'] for v in choices) == {'open': 105, 'yes': 15}
    status = Counter(v['leader_status'] for v in choices)
    assert status == {'confirmed': 66, 'rejection': 31, 'replaced': 6, 'open': 17}
    print('One link restored', dict(status))


def benchmark():
    screened = rows('screening')
    repositories(screened)
    assert len({r['doi'].lower() for r in screened}) == len(screened) == 10797
    ids = {r['doi'] for r in screened if r['eligible'] == '1'}
    assert ids == {r['doi'] for r in rows('eligible')} and len(ids) == 5084
    assert [total(screened, k) for k in ['initial','collection','assigned','paired']] == [2604,1000,314,305]
    assert total([r for r in screened if r['initial']=='1'], 'eligible') == 1482
    availability = rows('eligible')
    assert len(availability) == len(ids)
    for item in availability:
        request = max(int(item[k]) for k in ('data_request', 'code_request'))
        assert request == int(item['mixed_pointer']) + int(item['request_no_pointer'])
    by_request = total(availability, 'request_no_pointer')
    assert (by_request, total(availability, 'mixed_pointer')) == (779, 402)
    print('Screened', len(screened), 'Eligible', len(ids), 'Request without public alternative', by_request)
    for name, size in [('main',180), ('holdout',48)]:
        papers = rows(name) if name == 'main' else rescore.calculate()
        assert len({r['study'] for r in papers}) == len(papers) == size
        if name == 'holdout':
            reported, = rows('holdout_rerun')
            assert reported['arm'] == 'agent_request'
            assert 0 <= int(reported['joint_support']) <= int(reported['studies']) == size
            assert total(papers, 'agent_request') == 23
            assert Counter(r['group'] for r in papers) == {k: 8 for k in set(r['group'] for r in papers)}
            assert all(r['agent_single'] == r['agent_auto'] for r in papers if r['agent_cells'] > 1)
            continue
        outcomes = ['intact','damaged','agent_auto','rules_auto','agent_request','rules_request','agent_single','rules_single']
        totals = [total(papers, key) for key in outcomes]
        assert totals == [174,16,18,26,101,72,63,59]
        print(name, dict(zip(outcomes, totals)))
        print(f'Controlled recovery: {totals[1]} to {totals[4]} of {size} ({totals[4]/totals[1]:.1f}-fold)')
        print('Returned cells', [total(papers, m+'_cells') for m in ('agent','rules')])
        for r in rows('intact'):
            for measure in ['alerts','edits']:
                assert total(papers, r['method'].lower()+'_intact_'+measure[:-1]) == int(r[measure])
        losses = [r for r in papers if r['intact']=='1' and r['damaged']=='0']
        assert len(losses)==158
        assert set(Counter(r['group'] for r in papers).values()) == {30}
        print('Losses / recovered by agent / recovered by rules')
        for k in sorted({r['group'] for r in losses}):
            group = [r for r in losses if r['group']==k]
            print(k, len(group), total(group,'agent_request'), total(group,'rules_request'))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with Python assertions enabled.')
    paired_checks()
    comparisons()
    examples()
    benchmark()
