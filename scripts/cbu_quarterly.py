"""Quarterly CBU indicators: outflows, channel shares, period inflow totals, country amounts, revisions.

Run from the repository root. Exit codes:
  0  nothing new (or dry run)
  10 verified changes were applied to data/coverage.json, research.json and/or the monthly series
  20 attention needed: something new was found that could not be verified, or retrieval
     was partial (some sources timed out but documents were retrieved); status stays
     source_unavailable, a watcher issue is opened, but the job does not fail
  30 retrieval failed outright (nothing retrieved, or failures outnumber successes);
     the job fails

Rules
* Every figure must come with a recognised period (Q1, January–June, January–September, full year) and year.
* Outflows: within 0.6–1.6x of the same period a year earlier (when known) and increasing within the year.
* Channel shares: P2P, transfer systems and SWIFT all found and summing to 100 (+-0.3).
* Inflow totals: stored at the CBU's USD 100m precision; the build then requires them to match the
  sum of the monthly series, so a misread total stops the release.
* Countries (January–June, full year, Q1 shares): at least three countries in one document, each
  within 0.4–2.5x of the same period a year earlier (when known), and their sum not above the total.
* Revisions of past months: a run of at least six months that matches the series except one value
  (0.3–3% off), confirmed by a year-to-date total in the same document.
* Existing values are never overwritten. A different value for a stored period is reported.
"""
import argparse, hashlib, io, json, re, sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from cbu_watch import fetch, html_text, discover_pages, KEYWORDS, numbers, ytd_claims, source_health, record_failure, set_fetch_budget, published_date, partial_retrieval, incomplete_exit
import cbu_outflow_countries as destination_watch

ROOT = Path(__file__).resolve().parent.parent
REVIEW = ROOT / 'review'
SPAN_END = {'Q1': 3, 'H1': 6, '9M': 9, 'FY': 12}


def norm(text):
    t = text.replace(' ', ' ').replace(' ', ' ').lower()
    for a in '‘’ʻʼ`´':
        t = t.replace(a, "'")
    return (t.replace('ö', "o'").replace('ğ', "g'").replace('ş', 'sh').replace('ç', 'ch')
             .replace('ı', 'i').replace('—', '-').replace('–', '-'))


AMOUNT = re.compile(r"\$?\s?(\d{1,3}(?: \d{3})+|\d+(?:[.,]\d+)?)\s*(mlrd|млрд|mln|млн)")


def level(n, start=0):
    """First amount in n[start:] that states a level, not a change or a comparison."""
    for a in AMOUNT.finditer(n, start):
        after, before = n[a.end():a.end() + 30], n[max(0, a.start() - 40):a.start()]
        change = re.search(r"(?:увелич|вырос|рост|снизи|сократи|больше|меньше|прибав)\w*\s+(?:\S+\s+){0,2}на\s*\$?\s*$", before)
        if re.match(r"\s*(?:\S+\s+){0,2}\S*?(?:ga|га)\b", after) or re.search(r"(?:против|nisbatan|qarshi)\s*\$?\s*$", before) or change:
            continue
        return a
    return None


def to_mln(num, unit):
    v = float(num.replace(' ', '').replace(',', '.'))
    return v * 1000 if unit in ('mlrd', 'млрд') else v


PERIODS = [
    ('FY', r"yanvar\s*-\s*dekabr|январ\w*\s*-\s*декабр|yil yakun|йил якун|по итогам (?:\d{4} )?года|за (?:\d{4} )?год\b|\d{4}-yilda|\d{4} йилда|в \d{4} году|12 oy"),
    ('9M', r"yanvar\s*-\s*sent[ya]?abr|январ\w*\s*-\s*сентябр|\b9 oy|\b9 ой|9 месяц|девять месяцев|9 oylik"),
    ('H1', r"yanvar\s*-\s*iyun|январ\w*\s*-\s*июн|yarim yillik|ярим йиллик|полугоди|i yarim|birinchi yarim"),
    ('Q1', r"yanvar\s*-\s*mart|январ\w*\s*-\s*март|\bi chorak|\b1-chorak|\bi чорак|i квартал|первом квартале|первый квартал"),
]


def period_of(context):
    """(span, year) for the most specific period named in the context, or None."""
    c = norm(context)
    years = re.findall(r'\b(20[12]\d)\b', c)
    if not years:
        return None
    found = [(c.rfind(m.group(0)), span) for span, rx in PERIODS for m in re.finditer(rx, c)]
    if not found:
        return None
    span = max(found)[1]
    return span, int(years[-1])


OUT_KW = r"chet elga yuborilgan|chiqib ketgan|olib chiqilgan|yuborilgan pul|чет элга юборилган|чиқиб кетган|исходящ|отправлен\w* за рубеж|за рубеж отправ|выведено|из узбекистана .{0,40}(?:отправ|переведен|выведен)"
IN_KW = r"kelib tush|o'zbekistonga .{0,80}o'tkazma|поступил|поступлен|келиб туш|ўзбекистонга .{0,80}ўтказма"
CHANNEL_KW = [r"p2p", r"pul o'tkazma tizim|an'anaviy|денежн\w* перевод\w* систем|традиционн|пул ўтказма тизим|анъанавий|системы денежных переводов|mto\b",
              r"swift"]
PERCENT = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:%|foiz|фоиз|процент)")

COUNTRIES = {
    'RU': r"rossiya|росси[йяию]", 'KZ': r"qozog'iston|казахстан|қозоғистон", 'US': r"\baqsh|\bсша\b|\bақш|qo'shma shtatlar",
    'KR': r"janubiy koreya|южн\w* коре|жанубий корея|koreya respublikasi", 'TR': r"turkiya|турци|туркия", 'GB': r"buyuk britaniya|великобритани|буюк британия",
    'KG': r"qirg'iziston|кыргызстан|киргиз|қирғизистон", 'EU': r"yevropa ittifoqi|евросоюз|стран\w* ес\b|европа иттифоқи|yevropa davlatlari|стран\w* европ",
    'LT': r"litva|литв", 'AE': r"birlashgan arab|оаэ|бааа", 'DE': r"germaniya|германи", 'PL': r"polsha|польш",
}


def sentences(text):
    return [s for s in re.split(r'(?<=[.!?;])\s+|\n{2,}', text) if s.strip()]


def extract(text):
    """Figures found in one document page. Each item: (kind, span, year, value, snippet)."""
    out, sents = [], sentences(text)
    for i, s in enumerate(sents):
        n = norm(s)
        ctx = ' '.join(sents[max(0, i - 2):i + 1])
        per = period_of(ctx)
        if not per:
            continue
        span, year = per
        snippet = s.strip()[:300]
        # outflows
        m = re.search(OUT_KW, n)
        if m:
            a = level(n, m.end()) or level(n)
            if a:
                out.append(('out', span, year, to_mln(*a.groups()), snippet))
        # inflow totals (verification and coverage records)
        elif re.search(IN_KW, n) and re.search(r"o'tkazma|перевод|ўтказма|трансфер", n) and 'p2p' not in n and 'swift' not in n:
            a = level(n)
            if a and a.group(2) in ('mlrd', 'млрд'):
                out.append(('in', span, year, to_mln(*a.groups()), snippet))
        # channels
        if 'p2p' in n and 'swift' in n:
            shares = []
            for kw in CHANNEL_KW:
                k = re.search(kw, n)
                if not k:
                    break
                p = PERCENT.search(n, k.end(), k.end() + 140) or PERCENT.search(n, max(0, k.start() - 70), k.start())
                if not p:
                    break
                shares.append(float(p.group(1).replace(',', '.')))
            if len(shares) == 3:
                out.append(('channels', span, year, shares, snippet))
        # countries (inflow context only)
        if not re.search(OUT_KW, n) and not destination_watch.OUT.search(destination_watch.norm(n)) and not (i and destination_watch.OUT.search(destination_watch.norm(sents[i-1])) and not re.search(IN_KW,n)):
            for cc, rx in COUNTRIES.items():
                for c in re.finditer(rx, n):
                    tail = n[c.end():c.end() + 60]
                    if any(re.search(r2, tail) for k2, r2 in COUNTRIES.items() if k2 != cc):
                        tail = tail[:min(x.start() for k2, r2 in COUNTRIES.items() if k2 != cc for x in [re.search(r2, tail)] if x)]
                    a = AMOUNT.search(tail)
                    pc = PERCENT.search(tail)
                    if a:
                        out.append(('country', span, year, (cc, to_mln(*a.groups())), snippet))
                        break
                    if pc and span == 'Q1':
                        out.append(('share', span, year, ('Europe' if cc == 'EU' else cc, float(pc.group(1).replace(',', '.'))), snippet))
                        break
    return out


def pages_of(url):
    raw = fetch(url.split('#')[0], tries=3, pause=5, timeout=20)
    if raw.startswith(b'%PDF'):
        from pypdf import PdfReader
        return [(n + 1, p.extract_text() or '') for n, p in enumerate(PdfReader(io.BytesIO(raw)).pages)]
    return [(1, html_text(raw))]


def gather(urls=None, health=None):
    """[(url, day, page, text)] for relevant CBU documents."""
    health = health if health is not None else source_health()
    docs = []
    targets = {u: None for u in urls} if urls else discover_pages(health)
    for url, day in targets.items():
        try:
            pages = pages_of(url)
            if not any(t.strip() for _,t in pages):
                raise ValueError('empty document')
            health['documents_retrieved'].append(url)
        except Exception as e:
            record_failure(health, 'document', url, e)
            continue
        whole = ' '.join(t for _, t in pages)
        if not urls and not KEYWORDS.search(whole):
            continue
        raw=None
        if not url.lower().endswith('.pdf'):
            try:
                raw=fetch(url, tries=3, pause=5, timeout=20).decode('utf-8','replace')
                day=published_date(raw,day)
            except Exception as e:
                record_failure(health,'publication date',url,e)
        docs += [(url, day, n, t) for n, t in pages]
        if not urls and not url.lower().endswith('.pdf'):
            try:
                raw = raw if raw is not None else fetch(url, tries=3, pause=5, timeout=20).decode('utf-8', 'replace')
            except Exception as e:
                record_failure(health, 'PDF discovery', url, e)
                continue
            for pdf in dict.fromkeys(re.findall(r'href="([^"]+\.pdf)"', raw, re.I)):
                pdf = pdf if pdf.startswith('http') else 'https://cbu.uz' + pdf
                if pdf.startswith('https://cbu.uz/'):
                    try:
                        pp=pages_of(pdf)
                        if not any(t.strip() for _,t in pp):
                            raise ValueError('PDF has no extractable text')
                        docs += [(pdf, day, n, t) for n,t in pp]
                        health['documents_retrieved'].append(pdf)
                    except Exception as e:
                        record_failure(health, 'PDF', pdf, e)
    return docs


def month_sum(series, year, end):
    vals = {r['period']: r['usd_million'] for r in series}
    months = [f'{year}-{m:02d}' for m in range(1, end + 1)]
    return sum(vals[m] for m in months) if all(m in vals for m in months) else None


def plan(docs, coverage, research, series):
    """Verified changes and items needing review."""
    cov = {(r['period'], r['direction']): r for r in coverage}
    accepted, review, ignored = [], [], []
    by_doc = {}
    for url, day, page, text in docs:
        for item in extract(text):
            by_doc.setdefault(url, []).append((page, day) + item)

    def prior(kind, span, year, cc=None):
        if kind == 'out':
            r = cov.get((f'{year - 1}-{span}', 'out'))
            if r:
                return r['rounded_usd_million']
            return research['historic_out'].get(str(year - 1)) if span == 'FY' else None
        key = {'H1': 'half', 'FY': 'annual'}.get(span)
        return research.get(key, {}).get(str(year - 1), {}).get(cc) if key else None

    for url, items in by_doc.items():
        # outflows and inflow totals
        for page, day, kind, span, year, value, snip in items:
            if kind not in ('out', 'in'):
                continue
            period, rounded = f'{year}-{span}', int(round(value / 100.0) * 100)
            ev = dict(url=url, page=page, day=day, text=snip)
            have = cov.get((period, kind))
            if have:
                st = have['rounded_usd_million']
                if abs(st - rounded) > 100:
                    (review if 0.6 * st <= rounded <= 1.6 * st else ignored).append(dict(what=f'{kind} {period}', found=rounded, stored=st, **ev))
                continue
            if kind == 'in':
                total = month_sum(series, year, SPAN_END[span])
                ok = total is not None and int(round(total / 100.0) * 100) == rounded
            else:
                p = prior('out', span, year)
                earlier = [r['rounded_usd_million'] for (pp, d), r in cov.items() if d == 'out' and pp[:4] == str(year) and SPAN_END[pp[5:]] < SPAN_END[span]]
                ok = (p is None or 0.6 * p <= rounded <= 1.6 * p) and all(rounded >= e for e in earlier) and rounded > 0
            entry = dict(type='coverage', period=period, direction=kind, value=rounded, **ev)
            ref = (month_sum(series, year, SPAN_END[span]) if kind == 'in' else prior('out', span, year))
            near = ref is None or 0.4 * ref <= rounded <= 2.5 * ref
            (accepted if ok else review if near else ignored).append(entry if ok else dict(entry, reason='failed checks'))
            if ok:
                cov[(period, kind)] = dict(period=period, direction=kind, rounded_usd_million=rounded)
        # channels
        for page, day, kind, span, year, shares, snip in items:
            if kind != 'channels':
                continue
            period = f'{year}-{span}'
            ev = dict(url=url, page=page, day=day, text=snip)
            if abs(sum(shares) - 100) > 0.3:
                ignored.append(dict(what=f'channels {period}', found=shares, reason='shares do not sum to 100', **ev))
                continue
            have = cov.get((period, 'in'))
            if have and have.get('channel_value_pct'):
                if any(abs(a - b) > 0.2 for a, b in zip(have['channel_value_pct'], shares)):
                    review.append(dict(what=f'channels {period}', found=shares, stored=have['channel_value_pct'], **ev))
                continue
            accepted.append(dict(type='channels', period=period, value=shares, **ev))
        # countries
        groups = {}
        for page, day, kind, span, year, value, snip in items:
            if kind in ('country', 'share'):
                groups.setdefault((kind, span, year), {}).setdefault(value[0], (value[1], page, day, snip))
        for (kind, span, year), found in groups.items():
            if (kind == 'country' and span not in ('H1', 'FY')) or (kind=='share' and span!='Q1'):
                continue
            key = 'q1_pct' if kind == 'share' else {'H1': 'half', 'FY': 'annual'}[span]
            ev = dict(url=url, page=next(iter(found.values()))[1], day=next(iter(found.values()))[2])
            values = {cc: v[0] for cc, v in found.items()}
            stored = research.get(key, {}).get(str(year))
            if stored:
                diff = {cc: (v, stored[cc]) for cc, v in values.items() if cc in stored and abs(v - stored[cc]) > max(1, 0.01 * stored[cc])}
                real = {cc: d for cc, d in diff.items() if 0.5 * d[1] <= d[0] <= 2 * d[1]}
                if real:
                    review.append(dict(what=f'{key} {year}', differs=real, **ev))
                elif diff:
                    ignored.append(dict(what=f'{key} {year}', differs=diff, **ev))
                continue
            if len(values) < 3:
                continue
            def checks_near(vals):
                if kind == 'share':
                    return sum(v for k, v in vals.items() if k != 'Other') <= 110
                return all(0.25 * prior('c', span, year, cc) <= v <= 4 * prior('c', span, year, cc) for cc, v in vals.items() if prior('c', span, year, cc))
            if kind == 'share':
                ok = sum(values.values()) <= 100.1
                if ok and sum(values.values()) < 99.9:
                    values['Other'] = round(100 - sum(values.values()), 1)
            else:
                total = month_sum(series, year, SPAN_END[span])
                checks = [0.4 * prior('c', span, year, cc) <= v <= 2.5 * prior('c', span, year, cc) for cc, v in values.items() if prior('c', span, year, cc)]
                ok = all(checks) and (total is None or sum(values.values()) <= total * 1.01)
                values = {cc: (int(round(v)) if v >= 10 else round(v, 1)) for cc, v in values.items()}
            entry = dict(type='countries', key=key, year=str(year), value=values, **ev)
            (accepted if ok else review if checks_near(values) else ignored).append(entry if ok else dict(entry, reason='failed checks'))
    # revisions of past months
    vals = [r['usd_million'] for r in series]
    for url, day, page, text in docs:
        toks = numbers(text)
        for y0 in range(0, len(vals) - 6, 12):
            year_vals = vals[y0:y0 + 12]
            L = len(year_vals)
            for start in range(len(toks) - L + 1):
                window = toks[start:start + L]
                off = [j for j in range(L) if window[j] != year_vals[j]]
                if len(off) != 1:
                    continue
                j = off[0]
                if not (0.003 * year_vals[j] < abs(window[j] - year_vals[j]) <= 0.03 * year_vals[j]):
                    continue
                if any(abs(window[x] - year_vals[x]) > 0 for x in range(L) if x != j):
                    continue
                year = 2019 + y0 // 12
                claims = ytd_claims(text, L - 1)
                new_sum, old_sum = sum(window), sum(year_vals)
                confirmed = any(abs(c - new_sum) <= 70 and abs(c - old_sum) > abs(c - new_sum) for c in claims)
                entry = dict(type='revision', period=series[y0 + j]['period'], old=year_vals[j], value=window[j], url=url, page=page, day=day)
                (accepted if confirmed and day else review).append(entry if confirmed and day else dict(entry, reason='missing release date or no confirming total'))
    # de-duplicate
    seen, uniq = set(), []
    for a in accepted:
        k = (a['type'], a.get('period') or a.get('key'), a.get('direction') or a.get('year'))
        if k not in seen:
            seen.add(k)
            uniq.append(a)
    plan.ignored = ignored
    return uniq, review


def apply(changes, coverage, research, series):
    sources = research['sources']
    today = date.today().strftime('%Y%m%d')
    for n, ch in enumerate(changes):
        sid = ('O'+hashlib.sha256(f"{ch['url']}#{ch['page']}".encode()).hexdigest()[:12]) if ch['type']=='country_out' else f'Q{today}{n:02d}'[:16]
        sources[sid] = ch['url'].split('#')[0] + (f"#page={ch['page']}" if ch['url'].lower().split('#')[0].endswith('.pdf') else '')
        if ch['type'] == 'coverage':
            rec = next((r for r in coverage if r['period'] == ch['period'] and r['direction'] == ch['direction']), None)
            if not rec:
                coverage.append(dict(period=ch['period'], direction=ch['direction'], source=sid, page=ch['page'], rounded_usd_million=ch['value'],
                                     transactions=None, unique_people=None, female_people=None, channel_value_pct=None))
        elif ch['type'] == 'channels':
            rec = next((r for r in coverage if r['period'] == ch['period'] and r['direction'] == 'in'), None)
            if rec:
                rec['channel_value_pct'] = ch['value']
            else:
                ch['pending'] = 'needs the inflow total for the same period'
        elif ch['type'] in ('countries', 'country_out'):
            research.setdefault(ch['key'], {})[ch['year']] = ch['value']
            research.setdefault('country_sources',{}).setdefault(ch['key'],{})[ch['year']]=sid
            if ch['type'] == 'country_out':
                research.setdefault(ch['key'] + '_partial', {})[ch['year']] = sid
        elif ch['type'] == 'revision':
            row = next(r for r in series if r['period'] == ch['period'])
            row.update(usd_million=ch['value'], status='revised', source=sid, release_date=ch['day'])
    return [c for c in changes if not c.get('pending')]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--url', action='append')
    a = ap.parse_args()
    set_fetch_budget(12*60 if a.dry_run else 24*60)
    cov_path, res_path, ser_path, cbu_path = ROOT / 'data/coverage.json', ROOT / 'research.json', ROOT / 'data/remittances_series.json', ROOT / 'cbu.json'
    coverage, research, series = (json.loads(p.read_text()) for p in (cov_path, res_path, ser_path))
    health = source_health()
    docs = gather(a.url, health)
    changes, review = plan(docs, coverage, research, series)
    # Annual reports are scanned only by the explicit destination parser.
    annual_docs, errors = destination_watch.annual_documents(pages_of) if not a.url else ([], [])
    destinations, destination_review = destination_watch.plan(docs + annual_docs, coverage, research)
    changes += destinations
    review += destination_review + errors
    REVIEW.mkdir(exist_ok=True)
    ignored = getattr(plan, 'ignored', [])
    incomplete=bool(health['failures'] or errors or not health['documents_retrieved'])
    status=('updated_with_source_errors' if incomplete else 'updated') if changes else ('source_unavailable' if incomplete else 'review_needed' if review else 'checked_no_new_release')
    (REVIEW / 'quarterly.json').write_text(json.dumps(dict(documents=len({d[0] for d in docs + annual_docs}), accepted=changes, review=review, ignored=ignored, status=status, partial_retrieval=partial_retrieval(health, len(errors)), source_health=health), ensure_ascii=False, indent=2))
    print('documents read:', len({d[0] for d in docs}))
    for c in changes:
        print('VERIFIED', json.dumps({k: v for k, v in c.items() if k != 'text'}, ensure_ascii=False))
    for r in review:
        print('REVIEW  ', json.dumps({k: v for k, v in r.items() if k != 'text'}, ensure_ascii=False))
    for r in ignored:
        print('IGNORED ', json.dumps({k: v for k, v in r.items() if k != 'text'}, ensure_ascii=False))
    if a.dry_run:
        if incomplete: sys.exit(incomplete_exit(health, dry_run=True, extra_failures=len(errors)))
        return
    if changes:
        applied = apply(changes, coverage, research, series)
        if applied:
            cov_path.write_text(json.dumps(coverage, ensure_ascii=False, indent=2) + '\n')
            res_path.write_text(json.dumps(research, ensure_ascii=False, indent=2) + '\n')
            ser_path.write_text(json.dumps(series, indent=2) + '\n')
            cbu = json.loads(cbu_path.read_text())
            cbu['months'] = [r['usd_million'] for r in series]
            for row in series:
                if row['source'] not in cbu['sources'] and row['source'] in research['sources']:
                    cbu['sources'][row['source']]=research['sources'][row['source']]
            cbu_path.write_text(json.dumps(cbu, ensure_ascii=False, indent=2) + '\n')
            (REVIEW / 'quarterly_applied.json').write_text(json.dumps(applied, ensure_ascii=False, indent=2))
            sys.exit(10)
    if incomplete:
        print('SOURCE UNAVAILABLE: quarterly check incomplete')
        if partial_retrieval(health, len(errors)):
            print('Partial retrieval:', len(health['documents_retrieved']), 'documents retrieved,',
                  len(health['failures']) + len(errors), 'sources failed; recorded and issued, job not failed')
        sys.exit(incomplete_exit(health, extra_failures=len(errors)))
    if review:
        sys.exit(20)


if __name__ == '__main__':
    main()
