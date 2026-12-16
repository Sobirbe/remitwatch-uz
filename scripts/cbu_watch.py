"""Watch CBU publications for the next monthly cross-border inflow figure.

Run from the repository root. Exit codes:
  0  nothing new (or dry run)
  10 a new month was found and verified; observation written to review/observation.json
  20 a relevant publication mentions the next month but the value could not be verified;
     details written to review/cbu_watch.json for a human to check

A value is accepted only when
  * it follows a run of at least four numbers that match the months already in the series
    (so it comes from the same monthly table or chart, not from unrelated text), and
  * the year-to-date total stated in the same publications agrees with it, or the same value
    is found in two different documents, and
  * it lies within plausible bounds of the previous month and of the same month a year earlier.
"""
import argparse, html, io, json, re, sys, time, urllib.request
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REVIEW = ROOT / 'review'
UA = {'User-Agent': 'RemitWatchUZ/1.0 (+https://github.com/Sobirbe/remitwatch-uz)'}
FEEDS = ['https://cbu.uz/uz/press_center/news/rss/', 'https://cbu.uz/ru/press_center/news/rss/']
LISTS = ['https://cbu.uz/uz/press_center/releases/', 'https://cbu.uz/ru/press_center/releases/']
TRANSFER = r"pul\s+(?:o.?|ö)tkazma|transchegaraviy|пул\s+ўтказма|денежн\w*\s+перевод|трансграничн\w*\s+(?:денежн\w*\s+)?перевод"
KEYWORDS = re.compile(r"valyuta bozor|pul (?:o.?|ö)tkazma|transchegaraviy|matbuot anjuman|içki valyuta|денежн\w* перевод|валютн\w* рын|трансгранич|пресс-конференц|ички валюта|пул ўтказма", re.I)
MONTHS = {
    'uz': ['yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avgust', 'sentabr', 'oktabr', 'noyabr', 'dekabr'],
    'cy': ['январ', 'феврал', 'март', 'апрел', 'май', 'июн', 'июл', 'август', 'сентябр', 'октябр', 'ноябр', 'декабр'],
    'ru': ['январ', 'феврал', 'март', 'апрел', 'ма[йя]', 'июн', 'июл', 'август', 'сентябр', 'октябр', 'ноябр', 'декабр'],
}
ALT = {8: ['sentyabr'], 9: ['oktyabr']}


def fetch(url, tries=3):
    for attempt in range(tries):
        time.sleep(0.8)  # be gentle with cbu.uz; it refuses bursts
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except Exception:
            if attempt == tries - 1:
                raise
            time.sleep(3 * 2 ** attempt)


def pdf_text(raw):
    from pypdf import PdfReader
    return '\n'.join((p.extract_text() or '') for p in PdfReader(io.BytesIO(raw)).pages)


def html_text(raw):
    s = raw.decode('utf-8', 'replace')
    s = re.sub(r'(?is)<(script|style).*?</\1>', ' ', s)
    return html.unescape(re.sub(r'<[^>]+>', ' ', s))


def numbers(text):
    """Integers as printed in CBU documents: '1 924', '1924', '1 924,0'. Decimals are dropped."""
    text = text.replace(' ', ' ').replace(' ', ' ')
    out = []
    for m in re.finditer(r'(?<![\d.,])(\d{1,3}(?: \d{3})+|\d+)(?:[.,]\d+)?(?![\d])', text):
        out.append(int(m.group(1).replace(' ', '')))
    return out


def close(a, b):
    return abs(a - b) <= max(2, 0.003 * b)


def anchored(tokens, known, min_run=4):
    """Values that follow a run of >= min_run tokens matching the tail of `known` (stride 1 or 2)."""
    hits = []
    for stride in (1, 2):
        for end in range(len(tokens)):
            run = 0
            while run < len(known) and end - run * stride >= 0 and close(tokens[end - run * stride], known[-1 - run]):
                run += 1
            if run >= min_run and end + stride < len(tokens):
                hits.append((tokens[end + stride], run, stride))
    return hits


def ytd_claims(text, month):
    """Year-to-date totals (USD million) stated for January–<month> in UZ/CY/RU text."""
    t = text.replace(' ', ' ')
    names = [MONTHS['uz'][month], MONTHS['cy'][month], MONTHS['ru'][month]] + ALT.get(month, [])
    claims = []
    for m in re.finditer(r'(\d{1,2}[.,]\d{1,3})\s*(mlrd|млрд)', t, re.I):
        window = t[max(0, m.start() - 420):m.start()].lower()
        if any(re.search(n, window) for n in names) or re.search(rf'\b{month + 1}\s*(oy|ой|месяц|-?oylik)', window):
            claims.append(float(m.group(1).replace(',', '.')) * 1000)
    return claims


def discover_pages():
    """{url: published date} for recent CBU feed items and press releases."""
    pages = {}
    for feed in FEEDS:
        try:
            raw = fetch(feed).decode('utf-8', 'replace')
        except Exception as e:
            print('feed unavailable', feed, e)
            continue
        for item in re.findall(r'(?s)<item>(.*?)</item>', raw)[:40]:
            title = html.unescape(re.sub(r'<[^>]+>', '', (re.search(r'(?s)<title>(.*?)</title>', item) or [None, ''])[1]))
            link = (re.search(r'(?s)<link>(.*?)</link>', item) or [None, ''])[1].strip()
            pub = (re.search(r'(?s)<pubDate>(.*?)</pubDate>', item) or [None, ''])[1].strip()
            if link and KEYWORDS.search(title + ' ' + item):
                try:
                    day = parsedate_to_datetime(pub).date().isoformat()
                except Exception:
                    day = date.today().isoformat()
                pages[link] = day
    for listing in LISTS:
        try:
            raw = fetch(listing).decode('utf-8', 'replace')
        except Exception as e:
            print('list unavailable', listing, e)
            continue
        for path in dict.fromkeys(re.findall(r'href="(/(?:uz|ru)/press_center/releases/\d+/)"', raw)).keys():
            pages.setdefault('https://cbu.uz' + path, date.today().isoformat())
            if len(pages) > 60:
                break
    return pages


def candidates(pretend_last=None):
    """(url, published date, text) for recent CBU documents that look relevant."""
    pages = discover_pages()
    docs = []
    for url, day in pages.items():
        try:
            raw = fetch(url)
        except Exception as e:
            print('page unavailable', url, e)
            continue
        text = html_text(raw)
        if not KEYWORDS.search(text):
            continue
        docs.append((url, day, text))
        for pdf in dict.fromkeys(re.findall(r'href="([^"]+\.pdf)"', raw.decode('utf-8', 'replace'), re.I)).keys():
            pdf = pdf if pdf.startswith('http') else 'https://cbu.uz' + pdf
            if not pdf.startswith('https://cbu.uz/'):
                continue
            try:
                docs.append((pdf, day, pdf_text(fetch(pdf))))
            except Exception as e:
                print('pdf unreadable', pdf, e)
    return docs


def decide(series, docs, pretend_last=None):
    vals = [r['usd_million'] for r in series]
    periods = [r['period'] for r in series]
    if pretend_last:
        cut = periods.index(pretend_last) + 1
        vals, periods = vals[:cut], periods[:cut]
    y, mth = map(int, periods[-1].split('-'))
    y, mth = (y + 1, 1) if mth == 12 else (y, mth + 1)
    target = f'{y}-{mth:02d}'
    known = vals[-12:]
    found, mentions = {}, []
    for url, day, text in docs:
        hits = anchored(numbers(text), known)
        for v, run, stride in hits:
            found.setdefault(v, []).append(dict(url=url, day=day, run=run, stride=stride))
        names = [MONTHS['uz'][mth - 1], MONTHS['cy'][mth - 1], MONTHS['ru'][mth - 1]] + ALT.get(mth - 1, [])
        low = text.lower()
        if (any(re.search(n, low) for n in names) or re.search(rf'\b{mth}\s*(oy|ой|месяц|-?oylik)', low)) and re.search(TRANSFER, text, re.I) and re.search(r'dollar|долл|\$', text, re.I):
            mentions.append(dict(url=url, day=day, ytd=ytd_claims(text, mth - 1)))
    year_start = len(vals) - (mth - 1)
    so_far = sum(vals[year_start:]) if mth > 1 else 0
    prev, last_year = vals[-1], vals[-12] if len(vals) >= 12 else None
    report = dict(target=target, checked=[d[0] for d in docs], candidates={}, mentions=mentions)
    accepted = None
    for v, where in sorted(found.items(), key=lambda kv: -len(kv[1])):
        plausible = 0.6 * prev <= v <= 1.5 * prev and (last_year is None or 0.5 * last_year <= v <= 1.8 * last_year)
        ytd_ok = any(abs(c - (so_far + v)) <= (5 if round(c) % 100 else 55) + 15 for m in mentions for c in m['ytd'])
        two_docs = len({w['url'] for w in where}) >= 2
        report['candidates'][v] = dict(sources=where, plausible=plausible, ytd_agrees=ytd_ok, two_documents=two_docs)
        if plausible and (ytd_ok or two_docs) and accepted is None:
            accepted = (v, where)
    return target, accepted, report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--pretend-last', help='treat this YYYY-MM as the latest known month (testing)')
    ap.add_argument('--url', action='append', help='check these document URLs instead of discovering')
    a = ap.parse_args()
    series = json.loads((ROOT / 'data/remittances_series.json').read_text())
    if a.url:
        docs = []
        for u in a.url:
            raw = fetch(u.split('#')[0])
            docs.append((u, date.today().isoformat(), pdf_text(raw) if raw.startswith(b'%PDF') else html_text(raw)))
    else:
        docs = candidates()
    target, accepted, report = decide(series, docs, a.pretend_last)
    REVIEW.mkdir(exist_ok=True)
    (REVIEW / 'cbu_watch.json').write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str))
    print('documents checked:', len(report['checked']))
    for u in report['checked']:
        print('  ', u)
    print('mentions of', target, ':', json.dumps(report['mentions'], ensure_ascii=False))
    print(json.dumps({k: report[k] for k in ('target', 'candidates')}, ensure_ascii=False, indent=1, default=str))
    if accepted:
        v, where = accepted
        src = 'M' + target.replace('-', '')
        obs = dict(period=target, usd_million=int(v), source=src, status='preliminary',
                   release_date=max(w['day'] for w in where), url=where[0]['url'].split('#')[0])
        (REVIEW / 'observation.json').write_text(json.dumps(obs, ensure_ascii=False))
        print('ACCEPTED', obs)
        sys.exit(0 if a.dry_run else 10)
    if report['mentions'] and not a.dry_run:
        print('NEEDS REVIEW: publications mention', target, 'but no verified value')
        sys.exit(20)
    print('Nothing new for', target)


if __name__ == '__main__':
    main()
