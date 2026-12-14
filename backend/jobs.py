import csv
import json
import os
import sys
from collections import defaultdict
from datetime import datetime
from decimal import Decimal

from psycopg.types.json import Jsonb

from .etl import (
    FX,
    REVIEW,
    ROOT,
    Flow,
    db,
    digest,
    fees,
    get,
    parse,
    payload,
    publish,
    rates,
)


def seed(c):
    for batch in json.loads((ROOT / "fx-seed.json").read_text()):
        day = datetime.strptime(batch[0]["Date"], "%d.%m.%Y").date()
        if not c.execute(
            "SELECT 1 FROM cbu_exchange_rates WHERE date=%s", (day,)
        ).fetchone():
            rates(c, batch)
    d = json.loads((ROOT.parent / "cbu.json").read_text())
    groups = defaultdict(list)
    for r in csv.DictReader((ROOT.parent / "site/flows.csv").open()):
        p = r["period"]
        annual = len(p) == 4
        half = p.endswith("-H1")
        url = (
            d["sources"][r["source"][0]]
            if r["series"] == "CBU"
            else "https://api.worldbank.org/v2/country/UZB/indicator/"
            + r["source"]
            + "?format=json"
        )
        groups[url].append(
            Flow(
                period=p[:4] + "-01-01" if annual or half else p + "-01",
                months=12 if annual else 6 if half else 1,
                series=r["series"],
                direction="inflow"
                if r["direction"] in ("in", "received")
                else "outflow",
                amount_usd=round(Decimal(r["usd_million"]) * 1000000, 4),
            )
        )
    research = json.loads((ROOT.parent / "site/data.json").read_text())["research"]
    sources = d["sources"] | research["sources"]
    for r in csv.DictReader((ROOT.parent / "site/countries.csv").open()):
        year = r["year"]
        kind = r["period"]
        cc = r["origin"]
        if cc in ("Europe", "Other"):
            continue
        is_share = kind == "q1_pct"
        groups[sources[r["source"]]].append(
            Flow(
                period=year + "-01-01",
                months=3 if is_share else 6 if kind.startswith("half") else 12,
                corridor_country=cc,
                direction="outflow" if kind.endswith("_out") else "inflow",
                amount_usd=None if is_share else Decimal(r["value"]) * 1000000,
                share_pct=Decimal(r["value"])
                if is_share
                else (78 if kind == "half" and cc == "RU" and year == "2025" else None),
            )
        )
    for field, direction in [("historic_in", "inflow"), ("historic_out", "outflow")]:
        for year, v in research[field].items():
            if year == "2024":
                continue
            src = (
                "T"
                if year <= "2019"
                else {"2020": "U", "2021": "V", "2022": "X", "2023": "Q", "2025": "J"}[
                    year
                ]
            )
            groups[sources[src]].append(
                Flow(
                    period=year + "-01-01",
                    months=12,
                    direction=direction,
                    amount_usd=Decimal(str(v)) * 1000000,
                )
            )
    for year, channels in research["annual_channels_million"].items():
        for channel, v in zip(["P2P", "MTO", "SWIFT"], channels, strict=True):
            groups[sources["J"]].append(
                Flow(
                    period=year + "-01-01",
                    months=12,
                    direction="inflow",
                    amount_usd=v * 1000000,
                    channel_type=channel,
                )
            )
    for year, src, channels, values in [
        (2025, "C", ["MTO", "P2P", "SWIFT"], d["channels"]),
        (2026, "H", d["H1_2026"]["order"], d["H1_2026"]["channels_pct"]),
    ]:
        for ch, v in zip(channels, values):
            groups[d["sources"][src]].append(
                Flow(
                    period=f"{year}-01-01",
                    months=6,
                    channel_type=ch,
                    direction="inflow",
                    share_pct=v,
                )
            )
    for r in json.loads((ROOT / "review.json").read_text()):
        groups[REVIEW].append(Flow(**r))
    return sum(publish(c, payload(rows, url)) for url, rows in groups.items())


def run(task):
    with db() as c:
        if task == "init":
            c.autocommit = True
            c.execute((ROOT / "schema.sql").read_text())
            if os.getenv("TIMESCALE") == "1":
                c.execute((ROOT / "timescale.sql").read_text())
        elif task == "seed":
            print(seed(c))
        elif task == "fx":
            print(rates(c, get(FX).json()))
        elif task == "fees":
            urls = json.loads(os.getenv("QUOTE_URLS", "[]"))
            if not urls:
                raise RuntimeError("No approved quote feeds configured")
            for url in urls:
                items = get(url).json()
                if not items:
                    raise ValueError("Empty quote feed")
                fees(c, url, items)
                c.commit()
        elif task == "stage":
            for source in json.loads(os.environ["RELEASES"]):
                url = source["url"]
                if not url.startswith("https://cbu.uz/"):
                    raise ValueError("CBU only")
                rows = parse(get(url).content)
                if any(x.series != "CBU" for x in rows):
                    raise ValueError("CBU only")
                p = payload(rows, url, source["date"])
                c.execute(
                    "INSERT INTO import_queue(digest,payload) VALUES(%s,%s) ON CONFLICT DO NOTHING",
                    (digest(p), Jsonb(p)),
                )
                print(digest(p))
        else:
            raise ValueError("unknown job")


if __name__ == "__main__":
    run(sys.argv[1])
