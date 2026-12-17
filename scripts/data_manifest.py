"""Portal manifest: every public data file with size and SHA-256, written to site/open-data.json at build time (drives the Open data page).
Not to be confused with scripts/open_data.py, which builds the open-data release under site/open-data/ (catalogue, dictionary, workbook)."""
import hashlib, json
from pathlib import Path

GROUPS = [
    ('core', 'Asosiy ma’lumotlar to‘plami|Асосий маълумотлар тўплами|Основной набор данных|Core dataset',
     'Oylik va yillik tushumlar, qamrov va prognozlar: JSON, SQLite va CSV.|Ойлик ва йиллик тушумлар, қамров ва прогнозлар: JSON, SQLite ва CSV.|Месячные и годовые поступления, охват и прогнозы: JSON, SQLite и CSV.|Monthly and annual inflows, coverage and projections as JSON, SQLite and CSV.',
     ['data.json', 'data.sqlite', 'flows.csv', 'annual-coverage.csv']),
    ('countries', 'Mamlakatlar bo‘yicha|Мамлакатлар бўйича|По странам|By country',
     'Mamlakat va yo‘nalish kesimidagi o‘tkazmalar, har bir mamlakat uchun alohida fayllar.|Мамлакат ва йўналиш кесимидаги ўтказмалар, ҳар бир мамлакат учун алоҳида файллар.|Переводы по странам и направлениям, отдельные файлы для каждой страны.|Transfers by country and direction, with one set of files per country.',
     ['countries.csv', 'country-inflows.csv', 'country-outflows.csv', 'country/*.csv']),
    ('fx', 'Valyuta kurslari|Валюта курслари|Курсы валют|Exchange rates',
     'Markaziy bankning rasmiy so‘m kurslari: kunlik va oylik CSV hamda arxiv JSON.|Марказий банкнинг расмий сўм курслари: кунлик ва ойлик CSV ҳамда архив JSON.|Официальные курсы ЦБ к суму: дневные и месячные CSV и архив JSON.|Official central bank rates against the sum: daily and monthly CSV plus the archive JSON.',
     ['exchange-rates/*.csv', 'exchange-rates/archive.json']),
    ('audit', 'Audit va izlanuvchanlik|Аудит ва изланувчанлик|Аудит и прослеживаемость|Audit and traceability',
     'Har bir kuzatuv manbasi, tuzatishlar tarixi va to‘liq nusxa.|Ҳар бир кузатув манбаси, тузатишлар тарихи ва тўлиқ нусха.|Источник каждого наблюдения, история ревизий и полный снимок.|The source of every observation, revision history and a full snapshot.',
     ['audit/*']),
    ('reports', 'Hisobotlar (PDF)|Ҳисоботлар (PDF)|Отчёты (PDF)|Reports (PDF)',
     'Yarim yillik va oylik hisobotlar.|Ярим йиллик ва ойлик ҳисоботлар.|Полугодовые и месячные отчёты.|Half-year and monthly reports.',
     ['20*.pdf', 'reports/*.pdf']),
    ('release', 'Ochiq ma’lumotlar relizi|Очиқ маълумотлар релизи|Релиз открытых данных|Open-data release',
     'Katalog, ma’lumotlar lug‘ati, Excel va tahliliy JSON qatlamlari.|Каталог, маълумотлар луғати, Excel ва таҳлилий JSON қатламлари.|Каталог, словарь данных, Excel и аналитические JSON-слои.|Catalogue, data dictionary, Excel workbook and the analytical JSON layers (early warning, macro, forecast).',
     ['open-data/*']),
]
FORMATS = {'.xlsx': 'XLSX', '.csv': 'CSV', '.json': 'JSON', '.sqlite': 'SQLite', '.pdf': 'PDF', '.zip': 'ZIP', '.html': 'HTML'}


def write_manifest(site, version):
    site = Path(site)
    groups, seen = [], set()
    for gid, title, desc, patterns in GROUPS:
        files = []
        for pattern in patterns:
            for path in sorted(site.glob(pattern)):
                rel = path.relative_to(site).as_posix()
                if not path.is_file() or rel in seen or rel == 'open-data.json':
                    continue
                seen.add(rel)
                data = path.read_bytes()
                files.append({'path': rel, 'format': FORMATS.get(path.suffix.lower(), path.suffix.lstrip('.').upper()),
                              'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
        if files:
            groups.append({'id': gid, 'title': title, 'desc': desc, 'files': files})
    (site / 'open-data.json').write_text(json.dumps({'version': version, 'groups': groups}, ensure_ascii=False, indent=1), encoding='utf-8')
    return groups


if __name__ == '__main__':
    # Re-run after test.py: it regenerates site/reports/*.pdf, so hashes are only final once the tests have run.
    groups = write_manifest('site', json.loads(Path('site/data.json').read_text(encoding='utf-8'))['audit']['version'])
    print('open-data.json:', sum(len(g['files']) for g in groups), 'files')
