"""Offline regressions for explicit outgoing-country breakdowns."""
import copy, json
from pathlib import Path
from cbu_outflow_countries import links, candidates, plan
from cbu_quarterly import apply
ROOT=Path(__file__).resolve().parent.parent
research=json.loads((ROOT/'research.json').read_text())
coverage=json.loads((ROOT/'data/coverage.json').read_text())
# A compact fixture reproduces the documented 2024 report structure/amounts.
text=("2024-yil davomida xorijiy davlatlarga yuborilgan pul o‘tkazmalari hajmi 2,8 mlrd dollarni tashkil etdi. "
      "O‘tkazmalarning 72 foizi 5 ta mamlakat: Birlashgan Arab Amirliklari (590 mln doll), Xitoy (564 mln doll), "
      "Rossiya (361 mln doll), Turkiya (336 mln doll), AQSh (179 mln doll).")
url='https://cbu.uz/example.pdf'
doc=lambda t,u=url: (u,'2026-12-16',110,t)
assert list(candidates(text))[0]['values']==research['annual_out']['2024']
assert plan([doc(text)],coverage,research)==([],[])
r=copy.deepcopy(research); del r['annual_out']['2024']
changes,review=plan([doc(text)],coverage,r)
assert len(changes)==1 and not review and changes[0]['value']==research['annual_out']['2024']
assert apply(changes,copy.deepcopy(coverage),r,[])
assert r['annual_out']['2024']==research['annual_out']['2024']
assert r['sources'][r['annual_out_partial']['2024']]==url+'#page=110'
assert plan([doc(text)],coverage,r)==([],[])
# New FY and H1 observations (synthetic), missing values must never become zero.
fixture=copy.deepcopy(research)
fixture['annual_out'].pop('2025',None)
fixture['half_out'].pop('2025',None)
future=text.replace('2024-yil','2025-yil').replace('2,8 mlrd','2,7 mlrd').replace('72 foizi','75 foizi')
a,rev=plan([doc(future)],coverage,fixture); assert len(a)==1 and not rev and a[0]['year']=='2025'
half=future.replace('2025-yil davomida','2025-yil yanvar–iyun oylarida').replace('2,7 mlrd','1,2 mlrd').replace('75 foizi','80 foizi').replace('590','200').replace('564','260').replace('361','160').replace('336','170').replace('179','170')
a,rev=plan([doc(half)],coverage,fixture);assert len(a)==1 and not rev and a[0]['key']=='half_out'
a,rev=plan([doc(future.replace('75 foizi','12 foizi'))],coverage,fixture);assert not a and rev
a,rev=plan([doc(future.replace('5 ta mamlakat','6 ta mamlakat'))],coverage,fixture);assert not a and rev
a,rev=plan([doc(future),doc(future.replace('590','600'),'https://cbu.uz/other.pdf')],coverage,fixture);assert not a and rev
assert plan([doc(future.replace('xorijiy davlatlarga yuborilgan','xorijdan kelib tushgan'))],coverage,research)==([],[])
assert plan([doc(future,'https://not-cbu.example/report.pdf')],coverage,fixture)==([],[])
assert links('<a href="/upload/report.pdf"><span>Markaziy bankning 2025 yil uchun hisoboti</span></a>')==[(2025,'https://cbu.uz/upload/report.pdf')]
print('CBU destination outflow tests passed')
