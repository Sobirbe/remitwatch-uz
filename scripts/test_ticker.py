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
    assert result[4]['value']==9.125
    assert result[5:]==data['indicators'][5:]
from datetime import date
raw=[dict(Date=date.today().strftime('%d.%m.%Y'),Ccy=c,Rate='200',Nominal='10',Diff='2') for c in t.fx.codes]
items,_=t.rates(json.dumps(raw))
assert len(items)==3 and all(i['value']==20 and i['delta']==1.0101 for i in items)
