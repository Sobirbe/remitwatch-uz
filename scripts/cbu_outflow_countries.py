"""Conservative country-destination outflow extraction for CBU releases and annual reports.

Only accept an explicitly dated outgoing personal-transfer sentence followed by a
country breakdown with stated dollar amounts, declared coverage and a matching
national total. Tables, images, conflicting figures and unfamiliar layouts are
reviewed rather than guessed. All amounts are USD million.
"""
import html
import re
from datetime import date
from urllib.parse import urljoin, urlsplit
from cbu_watch import fetch

INDEX = 'https://cbu.uz/uz/publications/annual-report/'
OUT = re.compile(r"(?:xorijiy davlatlarga|chet elga|xorijga|chet davlatlarga)\s+(?:yuborilgan|jo'natilgan|o'tkazilgan)\s+(?:pul\s+)?o'tkazma|(?:из узбекистана.{0,50}(?:за рубеж|за границ)|(?:исходящ\w*|отправлен\w* за рубеж).{0,40}перевод)|(?:remittances|money transfers|cross-border transfers)\s+(?:sent|transferred)\s+(?:abroad|from uzbekistan)|outgoing (?:remittances|money transfers|cross-border transfers)", re.I)
AMT = r"(\d{1,3}(?: \d{3})+|\d+(?:[.,]\d+)?)\s*(mln|mlrd|млн|млрд|million|billion)\s*(?:aqsh\s+|us\s+)?(?:doll\w*|долл\w*|usd)"
IN = re.compile(r"kelib tush|поступил|inflows|received from abroad", re.I)
FY = re.compile(r"\b(20\d{2})(?:-yil(?:da| davomida| yakun\w*)|\s+йил(?:да| давомида)|\s+года|\s+год\b)|\b(?:in|during)\s+(20\d{2})\b", re.I)
H1 = re.compile(r"yanvar\s*-\s*iyun|январ\w*\s*-\s*июн|january\s*-\s*june|first half|полугоди|yarim yillik", re.I)
OTHER_PERIOD = re.compile(r"9\s*(?:oy|month|месяц)|jan(?:uary)?\s*-\s*sep|yanvar\s*-\s*sent|январ\w*\s*-\s*сент|(?:first|third) quarter|\b[1i]\s*chorak|yanvar\s*-\s*mart|январ\w*\s*-\s*март", re.I)
NAMES = {
 'AE': r"birlashgan arab amirliklari|оаэ|объединенные арабские эмираты|united arab emirates|uae",
 'CN': r"xitoy|китай|china", 'RU': r"rossiya|россия|russia", 'TR': r"turkiya|турция|turkey|türkiye",
 'US': r"aqsh|сша|united states|usa", 'KZ': r"qozog'iston|казахстан|kazakhstan",
 'KG': r"qirg'iziston|кыргызстан|киргизия|kyrgyzstan", 'KR': r"janubiy koreya|южная корея|south korea",
 'GB': r"buyuk britaniya|великобритания|united kingdom", 'DE': r"germaniya|германия|germany",
 'PL': r"polsha|польша|poland", 'TJ':r"tojikiston|таджикистан|tajikistan", 'IN':r"hindiston|индия|india",
}
COUNT = re.compile(r"\b(\d{1,2})\s*(?:ta\s+)?(?:mamlakat|davlat|countries|destination|стран)")
SHARE = re.compile(r"\b(\d{1,3}(?:[.,]\d+)?)\s*(?:%|foiz|фоиз|percent|процент)")
DETAIL = re.compile(r"mamlakat|davlat|countries|destinations|стран", re.I)

def norm(text):
    text = text.lower().replace('ё','е')
    for a in "‘’ʻʼ`´": text = text.replace(a, "'")
    return re.sub(r"\s+", " ", text.replace('–','-').replace('—','-')).strip()

def amount(m):
    v = float(m.group(1).replace(' ', '').replace(',', '.'))
    return round(v * (1000 if m.group(2) in ('mlrd','млрд','billion') else 1), 4)

def links(raw):
    """The report title, not the PDF filename, determines the reporting year."""
    result = []
    for href, title in re.findall(r'<a\b[^>]*\bhref=["\']([^"\']+\.pdf)["\'][^>]*>(.*?)</a>', raw, re.I|re.S):
        title = html.unescape(re.sub(r'<[^>]*>', ' ', title))
        m = re.search(r'\b(20\d{2})\s*yil\s+uchun\s+hisoboti', title, re.I)
        u = urljoin(INDEX, html.unescape(href))
        if m and urlsplit(u).scheme == 'https' and urlsplit(u).hostname == 'cbu.uz':
            result.append((int(m[1]),u))
    return sorted(set(result), reverse=True)

def annual_documents(pages_of, latest=2):
    docs, errors = [], []
    try:
        reports = links(fetch(INDEX).decode('utf-8','replace'))[:latest]
        if not reports: raise ValueError('annual report links not recognised')
    except Exception as e:
        return docs, [dict(url=INDEX, reason=str(e))]
    for year,url in reports:
        try:
            docs.extend((url, date.today().isoformat(), page, text) for page,text in pages_of(url) if OUT.search(norm(text)))
        except Exception as e:
            errors.append(dict(url=url, year=year, reason=str(e)))
    return docs, errors

def candidates(text):
    # Only adjacent sentences are associated: never scan a whole report page for country amounts.
    sents = re.split(r'(?<=[.!?;])\s+', norm(text))
    for i,s in enumerate(sents):
        if not OUT.search(s) or IN.search(s): continue
        if OTHER_PERIOD.search(s): continue
        year = re.search(r'\b(20\d{2})\b',s)
        if not year: continue
        span = 'H1' if H1.search(s) else 'FY' if FY.search(s) else None
        if not span: continue
        # Reject forecasts and observations for periods that have not ended.
        y=int(year[1]); today=date.today()
        if y>today.year or (y==today.year and (span=='FY' or today.month<=6)): continue
        if re.search(r'prognoz|forecast|projected|прогноз|kutilmoqda',s): continue
        next_s = sents[i+1] if i+1<len(sents) else ''
        clause = s if DETAIL.search(s) and COUNT.search(s) else next_s
        if IN.search(clause) or not DETAIL.search(clause): continue
        found = {}
        for cc,name in NAMES.items():
            matches = list(re.finditer(r'\b(?:'+name+r')(?:ga|dagi|da|ning)?\s*\(\s*'+AMT+r'\s*\)',clause))
            if len(matches)==1: found[cc] = amount(matches[0])
        if not found: continue
        declared = COUNT.search(clause)
        # The percentage must precede the country list, never a growth rate in a country item.
        prefix = clause[:min((m.start() for name in NAMES.values() for m in re.finditer(r'\b(?:'+name+r')\b',clause)),default=len(clause))]
        share = SHARE.search(prefix)
        totals = list(re.finditer(AMT,s))
        total = amount(totals[-1]) if totals else None
        yield dict(span=span, year=year[1], values=found, count=int(declared[1]) if declared else None,
                   share=float(share[1].replace(',','.')) if share else None, total=total, text=(s+' '+clause)[:1500])

def plan(docs, coverage, research):
    accepted, review, groups = [], [], {}
    for url,day,page,text in docs:
        if urlsplit(url).scheme!='https' or urlsplit(url).hostname!='cbu.uz': continue
        for c in candidates(text):
            key = 'half_out' if c['span']=='H1' else 'annual_out'
            c.update(key=key,url=url,day=day,page=page)
            groups.setdefault((key,c['year']),[]).append(c)
    for (key,year),items in groups.items():
        stored = research.get(key,{}).get(year)
        if stored:
            for c in items:
                if any(cc not in stored or abs(stored[cc]-v)>max(1,0.005*v) for cc,v in c['values'].items()):
                    review.append(dict(c,reason='existing period differs or has additional destinations; review before changing'))
            continue
        period = year+('-H1' if key=='half_out' else '-FY')
        national = next((r['rounded_usd_million'] for r in coverage if r['direction']=='out' and r['period']==period),None)
        if national is None:
            national = (research.get('h1Totals',{}).get('out',{}) if key=='half_out' else research.get('historic_out',{})).get(year)
        valid = []
        for c in items:
            v, total, share = c['values'], c['total'], c['share']
            # A national total from the existing series or the explicit preceding sentence is required.
            # 100m rounding in annual CBU totals allows a small percentage-point discrepancy.
            ok = (int(year)<=date.today().year and c['count']==len(v)>=3 and total and share is not None
                  and 0<share<=100 and all(x>0 for x in v.values()) and sum(v.values())<=total*1.02
                  and abs(sum(v.values())/total*100-share)<=2
                  and (national is None or abs(total-national)<=max(100,0.03*national)))
            if ok: valid.append(c)
            else: review.append(dict(c,reason='incomplete or inconsistent direction/period/country count/amounts/share/total'))
        if valid:
            if any(c['values']!=valid[0]['values'] for c in items):
                review.append(dict(key=key,year=year,reason='conflicting country amounts across publications',sources=[c['url'] for c in items]))
                continue
            c=valid[0]
            accepted.append(dict(type='country_out',key=key,year=year,value=c['values'],url=c['url'],page=c['page'],day=c['day'],text=c['text']))
    return accepted, review
