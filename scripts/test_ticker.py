import contextlib, io
import json
from unittest.mock import patch
import ticker as t

data=t.validate_snapshot(json.loads(t.FILE.read_text()))
with contextlib.redirect_stdout(io.StringIO()), patch.object(t.fx,'dump') as save:
    t.refresh(lambda _: 'malformed')
    save.assert_called_once_with(t.FILE.name,data)
with contextlib.redirect_stdout(io.StringIO()), patch.object(t.fx,'dump') as save:
    t.refresh(lambda _: 'dashboard__informer_title">Inflation</div>9.125%</div>')
    result=save.call_args.args[1]['indicators']
    assert result[4]==data['indicators'][4]
    assert result[5:]==data['indicators'][5:]
from datetime import date
raw=[dict(Date=date.today().strftime('%d.%m.%Y'),Ccy=c,Rate='200',Nominal='10',Diff='2') for c in t.fx.codes]
items,_=t.rates(json.dumps(raw))
assert len(items)==3 and all(i['value']==20 and i['delta']==1.0101 for i in items)

listing='<h3><a href="/en/monetary-policy/publications/press-releases/123/">At its meeting on 16 December 2026, the Central Bank Board decided to keep the policy rate at 14 percent per annum</a></h3>'
article='<h1>At its meeting on 16 December 2026, the Central Bank Board decided to keep the policy rate at 14 percent per annum</h1><article>In November 2026, annual headline inflation rose to 7 percent, up 0.5 percentage points from October.</article>'
if date.today()>=date(2026,12,16):
    policy,inflation=t.policy_release(listing,lambda _:article)
    assert policy['period']=='2026-12-16' and policy['value']==14
    assert inflation['period']=='2026-11' and inflation['release_date']=='2026-12-16' and inflation['value']==7
    _,missing=t.policy_release(listing,lambda _:article.replace('In November 2026,',''))
    assert missing is None
