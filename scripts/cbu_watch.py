"""Watch CBU publications for the next monthly cross-border inflow figure.

Run from the repository root. Exit codes:
  0  successful source check, nothing new (or successful dry run)
  10 a new month was found and verified; observation written to review/observation.json
  20 attention needed: a relevant publication mentions the next month but the value could
     not be verified, or retrieval was partial (some sources timed out but the scan
     retrieved documents); details in review/cbu_watch.json, status stays
     source_unavailable for partial retrieval (never "nothing new"), a watcher issue
     is opened, but the job itself does not fail
  30 source retrieval failed outright (nothing retrieved, or failures outnumber
     successes); no verified new value (never "nothing new"); the job fails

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
LISTS = [
    f'https://cbu.uz/{lang}/press_center/{section}/'+page
    for lang in ('uz','ru','en')
    for section in ('releases','reviews','presentations')
    for page in ('','?PAGEN_1=2','?PAGEN_1=3') if section=='releases' or not page
]
TRANSFER = r"pul\s+(?:o.?|ö)tkazma|transchegaraviy|пул\s+ўтказма|денежн\w*\s+перевод|трансграничн\w*\s+(?:денежн\w*\s+)?перевод|remittances|cross.border (?:money |personal )?transfers"
KEYWORDS = re.compile(r"valyuta bozor|pul (?:o.?|ö)tkazma|transchegaraviy|matbuot anjuman|içki valyuta|денежн\w* перевод|валютн\w* рын|трансгранич|пресс-конференц|ички валюта|пул ўтказма|foreign exchange market|currency market|remittances|money transfers|cross.border|press conference|labor market|labour market|mehnat bozori|рынок труда", re.I)
MONTHS = {
    'en': ['january','february','march','april','may','june','july','august','september','october','november','december'],
    'uz': ['yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avgust', 'sentabr', 'oktabr', 'noyabr', 'dekabr'],
    'cy': ['январ', 'феврал', 'март', 'апрел', 'май', 'июн', 'июл', 'август', 'сентябр', 'октябр', 'ноябр', 'декабр'],
    'ru': ['январ', 'феврал', 'март', 'апрел', 'ма[йя]', 'июн', 'июл', 'август', 'сентябр', 'октябр', 'ноябр', 'декабр'],
}
ALT = {8: ['sentyabr'], 9: ['oktyabr']}


_DEADLINE = None

def set_fetch_budget(seconds):
    global _DEADLINE
    _DEADLINE = time.monotonic()+seconds

def fetch(url, tries=5, pause=15, timeout=25):
    for attempt in range(tries):
        remaining = (_DEADLINE-time.monotonic()) if _DEADLINE is not None else 60
        if remaining < 3:
            raise TimeoutError("source discovery time budget exhausted")
        time.sleep(0.8)  # be gentle with cbu.uz; it refuses bursts
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=min(timeout,remaining-1)) as r:
                return r.read()
        except Exception:
            if attempt == tries - 1:
                raise
            time.sleep(min(pause * 2 ** attempt,max(0,remaining-3)))  # cbu.uz refusals come in bursts lasting minutes, not seconds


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
    names = [MONTHS['en'][month], MONTHS['uz'][month], MONTHS['cy'][month], MONTHS['ru'][month]] + ALT.get(month, [])
    claims = []
    for m in re.finditer(r'(\d{1,2}[.,]\d{1,3})\s*(mlrd|млрд)', t, re.I):
        window = t[max(0, m.start() - 420):m.start()].lower()
        if any(re.search(n, window) for n in names) or re.search(rf'\b{month + 1}\s*(oy|ой|месяц|-?oylik)', window):
            claims.append(float(m.group(1).replace(',', '.')) * 1000)
    for m in re.finditer(r'(?:USD\s*|US\$\s*|\$\s*)(\d{1,2}(?:\.\d{1,3})?)\s*billion',t,re.I):
        window=t[max(0,m.start()-320):m.start()+120].lower()
        if MONTHS['en'][month] in window and re.search(TRANSFER,window,re.I) and re.search(r'january|first|nine months|ten months|eleven months',window):
            claims.append(float(m[1])*1000)
    return claims


def record_failure(health, kind, url, error):
    health['failures'].append(dict(kind=kind, url=url, error=str(error)))
    print(f'::warning::{kind} unavailable {url}: {error}')


def source_health():
    return dict(discovery_ok=[], documents_retrieved=[], failures=[])


def partial_retrieval(health, extra_failures=0):
    """True when a scan retrieved documents despite some failed sources.

    Intermittent cbu.uz timeouts (run #20, 27 Dec 2026: one PDF and one listing
    timed out while the rest of the scan loaded) must stay visible as
    source_unavailable with a watcher issue, but must not fail the job or block
    downstream jobs. A total outage -- no document retrieved, including budget
    exhaustion before anything landed -- or a scan where failures outnumber
    successes is not partial and still fails loudly (exit 30)."""
    failures = len(health['failures']) + extra_failures
    successes = len(health['discovery_ok']) + len(health['documents_retrieved'])
    return bool(failures and health['documents_retrieved'] and failures <= successes)


def incomplete_exit(health, dry_run=False, extra_failures=0):
    """Exit code for an incomplete scan: 20 (attention, job passes) when partial,
    0 for a partial dry run, 30 (job fails) when retrieval failed outright."""
    if partial_retrieval(health, extra_failures):
        return 0 if dry_run else 20
    return 30


def discovery_status(health, docs, accepted, report):
    """A candidate may be published after verification; an incomplete scan must remain visible."""
    if accepted:
        return 'updated_with_source_errors' if health['failures'] else 'updated'
    if health['failures'] or not health['documents_retrieved']:
        return 'source_unavailable'
    if report['mentions'] or report['candidates']:
        return 'review_needed'
    return 'checked_no_new_release'


def published_date(raw, fallback=None):
    # The reference date in the body is not the publication date.
    if isinstance(raw,bytes):raw=raw.decode('utf-8','replace')
    m=re.search(r'<meta\b[^>]*itemprop=["\']datePublished["\'][^>]*content=["\'](20\d{2}-\d{2}-\d{2})',raw,re.I)
    candidate=m[1] if m else fallback
    try:
        d=date.fromisoformat(candidate)
        return d.isoformat() if d<=date.today() else None
    except (ValueError,TypeError):
        return None

def feed_is_valid_empty(raw):
    """A complete RSS document with a channel and no items is an empty feed (the RU feed is, as of 2026-12),
    not a retrieval failure; error pages and truncated bodies lack the closing tags."""
    return bool(re.search(r'<rss\b', raw) and '<channel>' in raw and '</channel>' in raw and '</rss>' in raw)


def discover_pages(health=None):
    """{url: published date} for recent CBU feed items and press releases.

    cbu.uz timeouts are intermittent (a page that timed out in one run loaded
    minutes later in the next), so failed feeds/listings get one second pass
    after the rest of discovery. A failure is recorded only if the retry also
    fails, keeping the source_unavailable status intact (see partial_retrieval)."""
    health = health if health is not None else source_health()
    pages = {}
    def feed(feed):
        raw = fetch(feed, tries=2, pause=5, timeout=10).decode('utf-8', 'replace')
        items = re.findall(r'(?s)<item(?:\s[^>]*)?>(.*?)</item>', raw)
        if not items and not feed_is_valid_empty(raw):
            raise ValueError('no RSS items returned')
        health['discovery_ok'].append(feed)
        for item in items[:40]:
            title = html.unescape(re.sub(r'<[^>]+>', '', (re.search(r'(?s)<title>(.*?)</title>', item) or [None, ''])[1]))
            link = (re.search(r'(?s)<link>(.*?)</link>', item) or [None, ''])[1].strip()
            pub = (re.search(r'(?s)<pubDate>(.*?)</pubDate>', item) or [None, ''])[1].strip()
            if link and KEYWORDS.search(title + ' ' + item):
                try:
                    day = parsedate_to_datetime(pub).date().isoformat()
                except Exception:
                    day = None
                pages[link] = day
    def listing(listing):
        raw = fetch(listing, tries=2, pause=5, timeout=10).decode('utf-8', 'replace')
        links = re.findall(r'<a\b[^>]*href=["\'](?:https://cbu\.uz)?(/(?:uz|ru|en)/press_center/(?:releases|reviews|presentations)/\d+/)["\'][^>]*>(.*?)</a>', raw,re.S|re.I)
        if not links:
            raise ValueError('no publication links returned')
        health['discovery_ok'].append(listing)
        for path, body in links:
            title=html.unescape(re.sub('<[^>]+>',' ',body))
            if KEYWORDS.search(title):
                pages.setdefault('https://cbu.uz' + path, None)
    retry = []
    for url in FEEDS:
        try: feed(url)
        except Exception: retry.append(('feed', url, feed))
    for url in LISTS:
        try: listing(url)
        except Exception: retry.append(('listing', url, listing))
    for kind, url, fn in retry:
        try: fn(url)
        except Exception as e: record_failure(health, kind, url, e)
    return pages


def candidates(pretend_last=None, health=None):
    """(url, published date, text) for recent CBU documents that look relevant.

    Failed pages/PDFs get one second pass after the rest of the scan (see
    discover_pages); a failure is recorded only if the retry also fails."""
    health = health if health is not None else source_health()
    pages = discover_pages(health)
    docs = []
    def page(url, day):
        raw = fetch(url, tries=3, pause=5, timeout=20)
        day = published_date(raw,day)
        text = html_text(raw)
        if len(text.strip()) < 100:
            raise ValueError("empty or unexpected page")
        health['documents_retrieved'].append(url)
        if not KEYWORDS.search(text):
            return
        docs.append((url, day, text))
        for pdf in dict.fromkeys(re.findall(r'href="([^"]+\.pdf)"', raw.decode('utf-8', 'replace'), re.I)).keys():
            pdf = pdf if pdf.startswith('http') else 'https://cbu.uz' + pdf
            if not pdf.startswith('https://cbu.uz/'):
                continue
            try:
                pdf_doc(pdf, day)
            except Exception:
                retry.append(('pdf', pdf, lambda u, d=day: pdf_doc(u, d)))
    def pdf_doc(pdf, day):
        extracted = pdf_text(fetch(pdf, tries=3, pause=5, timeout=20))
        if not extracted.strip():
            raise ValueError('PDF has no extractable text')
        docs.append((pdf, day, extracted))
        health['documents_retrieved'].append(pdf)
    retry = []
    for url, day in pages.items():
        try: page(url, day)
        except Exception: retry.append(('page', url, lambda u, d=day: page(u, d)))
    i = 0
    while i < len(retry):  # a retried page may queue its PDFs for their own retry
        kind, url, fn = retry[i]; i += 1
        try: fn(url)
        except Exception as e: record_failure(health, kind, url, e)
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
        names = [MONTHS['en'][mth - 1], MONTHS['uz'][mth - 1], MONTHS['cy'][mth - 1], MONTHS['ru'][mth - 1]] + ALT.get(mth - 1, [])
        low = text.lower()
        if (any(re.search(n, low) for n in names) or re.search(rf'\b{mth}\s*(oy|ой|месяц|-?oylik)', low)) and re.search(TRANSFER, text, re.I) and re.search(r'dollar|долл|\$', text, re.I):
            mentions.append(dict(url=url, day=day, ytd=ytd_claims(text, mth - 1)))
    year_start = len(vals) - (mth - 1)
    so_far = sum(vals[year_start:]) if mth > 1 else 0
    prev, last_year = vals[-1], vals[-12] if len(vals) >= 12 else None
    report = dict(target=target, checked=[d[0] for d in docs], candidates={}, mentions=mentions)
    verified = []
    for v, where in sorted(found.items(), key=lambda kv: -len(kv[1])):
        plausible = 0.6 * prev <= v <= 1.5 * prev and (last_year is None or 0.5 * last_year <= v <= 1.8 * last_year)
        ytd_ok = any(abs(c - (so_far + v)) <= (5 if round(c) % 100 else 55) + 15 for m in mentions for c in m['ytd'])
        two_docs = len({w['url'] for w in where}) >= 2
        report['candidates'][v] = dict(sources=where, plausible=plausible, ytd_agrees=ytd_ok, two_documents=two_docs)
        if plausible and (ytd_ok or two_docs):
            verified.append((v, where))
    # Conflicting verified candidates require review, never pick one by sort order.
    report['conflicting_candidates'] = [v for v,_ in verified] if len(verified)>1 else []
    return target, verified[0] if len(verified)==1 else None, report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--pretend-last', help='treat this YYYY-MM as the latest known month (testing)')
    ap.add_argument('--url', action='append', help='check these document URLs instead of discovering')
    a = ap.parse_args()
    set_fetch_budget(10*60 if a.dry_run else 24*60)
    series = json.loads((ROOT / 'data/remittances_series.json').read_text())
    health = source_health()
    if a.url:
        docs = []
        for u in a.url:
            try:
                raw = fetch(u.split('#')[0])
                extracted = pdf_text(raw) if raw.startswith(b'%PDF') else html_text(raw)
                if not extracted.strip():
                    raise ValueError('empty document')
                docs.append((u, published_date(raw), extracted))
                health['documents_retrieved'].append(u)
            except Exception as e:
                record_failure(health, 'explicit document', u, e)
    else:
        docs = candidates(health=health)
    target, accepted, report = decide(series, docs, a.pretend_last)
    if accepted and not a.dry_run:
        import calendar
        year,month=map(int,target.split('-'))
        end=date(year,month,calendar.monthrange(year,month)[1]).isoformat()
        dated=[w for w in accepted[1] if w['day'] and end<=w['day']<=date.today().isoformat()]
        if not dated:
            report['date_review']='Verified value lacks an explicit, valid source publication date'
            accepted=None
        else:
            accepted=(accepted[0],dated)
    report['source_health'] = health
    report['partial_retrieval'] = partial_retrieval(health)
    report['status'] = discovery_status(health, docs, accepted, report)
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
                   release_date=where[0]['day'], url=where[0]['url'].split('#')[0])
        (REVIEW / 'observation.json').write_text(json.dumps(obs, ensure_ascii=False))
        print('ACCEPTED', obs)
        if a.dry_run:
            sys.exit(incomplete_exit(health, dry_run=True) if health['failures'] else 0)
        sys.exit(10)
    if report['status'] == 'source_unavailable':
        print('SOURCE UNAVAILABLE: retrieval incomplete for', target, '; freshness cannot be confirmed')
        if report['partial_retrieval']:
            print('Partial retrieval:', len(health['documents_retrieved']), 'documents retrieved,',
                  len(health['failures']), 'sources failed; recorded and issued, job not failed')
        sys.exit(incomplete_exit(health, dry_run=a.dry_run))
    if report['status'] == 'review_needed':
        print('NEEDS REVIEW: candidate or related publication for', target, 'but no verified value')
        sys.exit(0 if a.dry_run else 20)
    print('CHECKED: no verified new release for', target)


if __name__ == '__main__':
    main()
