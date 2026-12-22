"""Optional post-study comparison of one declared JATS table and one mapped CSV.

No model, code execution, ranking, source selection, or repair. Always use a new
destination. Zero means agreement for the two checked columns in the declared set.
"""
import argparse
import csv
from decimal import Decimal
import html
import io
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET


def require(value, explanation):
    if not value:
        raise ValueError(explanation)


def local(path):
    require(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= 16000000,
            'Use a local, nonempty file of at most 16 MB for '+path.name+'.')
    s = path.read_text(encoding='utf-8-sig')
    require('\0' not in s, 'Use UTF-8 text.')
    return s


def unique_object(items):
    value = dict(items)
    require(len(value) == len(items), 'A JSON field is repeated.')
    return value


def config(path):
    obj = json.loads(local(path), object_pairs_hook=unique_object)
    require(isinstance(obj, dict), 'Expected a JSON object in '+path.name+'.')
    return obj


def field_name(v):
    return isinstance(v,str) and v.strip() == v and bool(v)


def unit(header,value):
    if not isinstance(value,str) or not value or value.strip()!=value:return False
    if value=='%' and re.fullmatch(r'%\s+(?:yield|ee|conversion|selectivity|removal|efficiency),?',header,re.I):return True
    if value in ('eV','meV') and header.endswith(')/'+value):return True
    u=re.escape(value)
    return bool(re.search(r'(?:\('+u+r'\)|\['+u+r'\])(?:\s*(?:[a-z]\)?|\[[a-z]\]))?$|[ ]'+u+r'$',header))


def scalar(v):
    s = v.strip().replace('−','-')
    require(re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d{1,3})?',s),
            'Expected one finite decimal value per cell.')
    return Decimal(s)


def article(source, scope):
    txt = local(source/'article.xml')
    require('<!ENTITY' not in txt.upper(), 'XML entity declarations are unsupported.')
    tables = [x for x in ET.fromstring(txt).findall('.//body//table-wrap')
              if x.get('id') == scope['table']]
    require(len(tables) == 1, 'Supply one uniquely identified body table in unnamespaced JATS.')
    ts = tables[0].findall('table')
    require(len(ts) == 1, 'Expected one flat table directly inside the declared table-wrap.')
    t = ts[0]
    require(len(t.findall('thead'))==len(t.findall('tbody'))==1, 'Use one header and one body.')
    header = t.findall('thead/tr')
    require(len(header)==1, 'Use a single header row.')
    def cells(row):
        require(all(c.tag in ('td','th') and c.get('colspan','1')==c.get('rowspan','1')=='1'
                    for c in row), 'Resolve merged cells before comparing records.')
        return [' '.join(''.join(c.itertext()).split()) for c in row]
    names = cells(header[0])
    require(names == scope['headers'], 'Declared headers differ from article.xml.')
    pos = [scope[k+'_column'] for k in ['identity','x','y']]
    require(all(type(i) is int and 1<=i<=len(names) for i in pos) and len(set(pos))==3,
            'Declare three distinct, one-based physical columns.')
    for col,role in zip(pos[1:],('x','y')):
        require(unit(names[col-1], scope[role+'_unit']), 'Check the article unit for '+role.upper()+'.')
    body = t.findall('tbody/tr')
    require(2<=len(body)<=250, 'This comparison supports 2 to 250 article rows.')
    for i,tr in enumerate(body,1):
        row = cells(tr)
        require(len(row)==len(names), 'Ragged article row '+str(i)+'.')
        require(all(not len(tr[p-1]) for p in pos), 'Use plain text in mapped article cells in row '+str(i)+'.')
        yield i, [row[p-1] for p in pos]


def external(source, scope, columns):
    filename=columns['file']
    require(field_name(filename) and not re.search(r'[\\/:]',filename) and filename.lower().endswith('.csv'),
            'Specify the base name of a CSV in materials/.')
    folder=source/'materials'
    require(folder.is_dir() and not folder.is_symlink() and folder.resolve().parent==source,
            'Use a local materials folder inside the release.')
    csv_path=folder/filename
    require(csv_path.resolve().parent==folder.resolve(), 'The CSV must be in materials/.')
    rows=csv.reader(io.StringIO(local(csv_path),newline=''), strict=True)
    header=next(rows,[])
    require(header and all(field_name(v) for v in header) and len(set(header))==len(header),
            'Use distinct, nonempty CSV headers.')
    wanted=[columns[k] for k in ('id','x','y')]
    require(all(field_name(v) and v in header for v in wanted) and len(set(wanted))==3,
            'Map three distinct, exact CSV headings in the JSON file.')
    for name,role in zip(wanted[1:],('x','y')):
        require(unit(name, scope[role+'_unit']), 'Check the CSV unit for '+role.upper()+'. No unit conversion is applied.')
    indices=[header.index(v) for v in wanted]
    for n,row in enumerate(rows,1):
        require(n<=250 and len(row)==len(header), 'Check width and record count at CSV data row '+str(n)+'.')
        yield n,[row[i] for i in indices]


def compare(source, mapping):
    source=source.resolve()
    scope=config(source/'scope.json')
    require(scope['domain'] in ['R','P','M','Q'], 'Use a recognized domain.')
    require(set(mapping)=={'file','id','x','y'}, 'The mapping must contain file, id, x and y.')
    members=scope['members']
    require(isinstance(members,list) and all(field_name(v) for v in members) and
            2<=len(members)<=250 and len(set(members))==len(members), 'Declare distinct, nonempty sample IDs.')
    issues=[]
    def inspect(rows,where):
        found={}
        for i,(key,x,y) in rows:
            if not field_name(key) or key in found:
                issues.append(dict(problem='missing, padded or repeated ID',location=where,row=i,sample=key))
                continue
            found[key]=(i,x,y)
        for key in sorted(set(members)-set(found)):
            issues.append(dict(problem='missing ID',location=where,sample=key))
        for key in sorted(set(found)-set(members)):
            issues.append(dict(problem='unexpected ID',location=where,row=found[key][0],sample=key))
        return found
    a=inspect(article(source,scope),'article.xml')
    b=inspect(external(source,scope,mapping),mapping['file'])
    if scope.get('conflict'):
        issues.append(dict(problem='unresolved source conflict in declaration',location='scope.json'))
    compared=0
    for key in members:
        if key not in a or key not in b:continue
        for col,axis in enumerate(('x','y'),1):
            v,w=a[key][col],b[key][col]
            try:
                equal=scalar(v)==scalar(w)
                compared+=1
                why='different values'
            except ValueError:
                equal=False
                why='missing or non-scalar entry'
            if not equal:
                issues.append(dict(problem=why,sample=key,quantity=axis.upper(),
                                   article_row=a[key][0],article_column=scope[axis+'_column'],
                                   csv_data_row=b[key][0],csv_header=mapping[axis],unit=scope[axis+'_unit'],
                                   article_value=v,csv_value=w))
    return dict(status='stop' if issues else 'matched', table=scope['table'],mapping=mapping,
                declared_records=len(members),compared_values=compared,issues=issues)


def write(report,out):
    out.mkdir(parents=True,exist_ok=False)
    (out/'comparison.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    title='Stop before making a recommendation' if report['issues'] else 'Declared pairs match the supplied CSV'
    lead=('Keep both sources. Resolve the discrepancy against original evidence before proceeding.'
          if report['issues'] else 'The two mapped quantities agree by ID for the declared records.')
    page=['<!doctype html><html lang="en"><meta charset="utf-8"><title>checkREP · CSV comparison</title>',
          '<style>body{max-width:820px;margin:3em auto;padding:0 16px;font:16px/1.5 Arial;color:#25353a}h1{font:32px Georgia}h2{font-size:18px}li{border-top:1px solid #bbb;padding:12px;overflow-wrap:anywhere}small{color:#565656}</style>',
          '<small>checkREP &nbsp; / &nbsp; Optional CSV comparison added after the study</small>',
          '<h1>'+title+'</h1><p>'+lead+'</p>']
    esc=lambda x: html.escape(str(x))
    page.append('<p>Table '+esc(report['table'])+' · '+esc(report['mapping']['file'])+' · '+
                str(report['declared_records'])+' declared records · '+str(report['compared_values'])+' numeric pairs of cells compared</p>')
    if report['issues']:
        page.append('<h2>Differences</h2><ol>')
        for issue in report['issues']:
            page.append('<li><strong>'+esc(issue['problem'])+'</strong><br>'+
                        ' · '.join(esc(k.replace('_',' '))+' '+esc(v) for k,v in issue.items() if k!='problem')+'</li>')
        page.append('</ol><p>Rows count from one after the header in each file.</p>')
    page.append('<p>Only IDs and two numeric fields were compared. Author code, factor settings, other files, measurement provenance and scientific interpretation remain unverified. No recommendation was generated and no data were changed.</p></html>')
    (out/'comparison.html').write_text('\n'.join(page),encoding='utf8')


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('release',type=Path,help='Folder with article.xml, scope.json and materials/')
    cli.add_argument('--map',type=Path,required=True,help='Mapping JSON with file, id, x and y')
    cli.add_argument('--out',type=Path,required=True,help='New folder outside the release')
    args=cli.parse_args()
    try:
        require(not args.out.exists() and not args.out.resolve().is_relative_to(args.release.resolve()),
                'Use a new output folder outside the release.')
        report=compare(args.release,config(args.map))
        write(report,args.out)
        print(('Stop. Resolve source differences before ranking.' if report['issues'] else
               'Declared pairs match the mapped CSV.'), 'See comparison.html.')
        return 2 if report['issues'] else 0
    except (OSError, ValueError, TypeError, KeyError, ET.ParseError, csv.Error) as e:
        print('No comparison. Check inputs.',str(e)[:250], file=sys.stderr)
        return 1

if __name__=='__main__':
    sys.exit(main())
