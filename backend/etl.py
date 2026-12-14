import hashlib
import io
import json
import os
import re
import time
import zipfile
from datetime import UTC, date, datetime
from decimal import Decimal as D
from pathlib import Path
from typing import Literal

import httpx
import pandas as pd
import psycopg
from psycopg.rows import dict_row
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent
FX = "https://cbu.uz/uz/arkhiv-kursov-valyut/json/"
REVIEW = "https://cbu.uz/upload/iblock/714/g0ht1xb5pejb0qpqkm0cplu8wvoufmtc/1.-Ichki-valyuta-bozori-9-oylik.pdf"
CODES = {"USD", "RUB", "EUR", "GBP", "KZT", "KRW", "TRY"}


def db():
    return psycopg.connect(
        os.environ["DATABASE_URL"], row_factory=dict_row, connect_timeout=10
    )


def get(url):
    if not url.startswith("https://"):
        raise ValueError("HTTPS required")
    for i in range(4):
        try:
            return httpx.get(url, timeout=35).raise_for_status()
        except httpx.HTTPStatusError as e:
            if e.response.status_code not in [408, 429, 500, 502, 503, 504] or i == 3:
                raise
        except httpx.TransportError:
            if i == 3:
                raise
        time.sleep(2**i)


class Flow(BaseModel):
    model_config = ConfigDict(
        extra="forbid", allow_inf_nan=False, str_strip_whitespace=True
    )
    period: date
    months: Literal[1, 3, 6, 9, 12]
    series: Literal["CBU", "WDI"] = "CBU"
    direction: Literal["inflow", "outflow"]
    corridor_country: str = Field(default="ALL", pattern="^([A-Z]{2}|ALL)$")
    region_uz: str = Field(default="ALL", pattern="^[A-Z0-9_-]{1,30}$")
    channel_type: Literal["ALL", "P2P", "MTO", "SWIFT"] = "ALL"
    amount_usd: D | None = Field(None, ge=0, max_digits=24, decimal_places=4)
    share_pct: D | None = Field(None, ge=0, le=100)
    yoy_growth_pct: D | None = None
    fx_supply_usd: D | None = Field(None, gt=0)

    @model_validator(mode="after")
    def valid(self):
        if (
            self.period.day != 1
            or (self.period.month - 1) % self.months
            or self.period.month + self.months > 13
        ):
            raise ValueError("invalid period")
        if self.amount_usd is None and self.share_pct is None:
            raise ValueError("missing measure")
        if self.fx_supply_usd and (
            self.direction != "inflow"
            or (self.region_uz, self.channel_type, self.corridor_country)
            != ("ALL",) * 3
        ):
            raise ValueError("denominator requires national inflow")
        return self


def payload(rows, url, released=None):
    if not url.startswith("https://") or not rows or len(rows) > 50000:
        raise ValueError("invalid source or batch size")
    seen = set()
    for x in rows:
        k = (
            x.period,
            x.months,
            x.series,
            x.direction,
            x.corridor_country,
            x.region_uz,
            x.channel_type,
        )
        if k in seen:
            raise ValueError("duplicate observation")
        seen.add(k)
    return {
        "source_url": url,
        "source_release_date": str(released) if released else None,
        "rows": [x.model_dump(mode="json") for x in rows],
    }


def digest(p):
    return hashlib.sha256(json.dumps(p, sort_keys=True).encode()).hexdigest()


def publish(c, p):
    r = c.execute(
        "INSERT INTO releases(source_url,source_release_date,digest) VALUES(%s,%s,%s) ON CONFLICT DO NOTHING RETURNING id",
        (p["source_url"], p["source_release_date"], digest(p)),
    ).fetchone()
    if not r:
        return 0
    fields = ",".join(Flow.model_fields)
    with c.cursor() as cur:
        cur.executemany(
            "INSERT INTO remittance_macro_flows ("
            + fields
            + ",source_release_date,release_id) VALUES ("
            + ",".join(["%s"] * (len(Flow.model_fields) + 2))
            + ")",
            [
                tuple(Flow.model_validate(row).model_dump().values())
                + (p["source_release_date"], r["id"])
                for row in p["rows"]
            ],
        )
    return len(p["rows"])


def parse(raw):
    if len(raw) > 12_000_000:
        raise ValueError("oversized file")
    if raw.startswith(b"%PDF"):
        text = " ".join(
            " ".join(p.extract_text() for p in PdfReader(io.BytesIO(raw)).pages).split()
        )
        match = re.search(
            r"(\d{4})-yilning yanvar-sentabr oylarida xalqaro pul ötkazmalari orqali Özbekistonga ([\d,]+) mlrd dollar .{1,100}?bölsa, ([\d,]+) mlrd dollar .{1,50}?hamda ([\d,]+) mlrd dollarlik ijobiy saldo",
            text,
        )
        supply = re.search(
            r"operatsiyalarini hisobga olmagan holda\) ([\d,]+) mlrd dollar", text
        )
        if not match or not supply:
            raise ValueError("unsupported review layout")
        y, a, b, n = match.groups()
        a, b, n, s = [D(v.replace(",", ".")) * 10**9 for v in [a, b, n, supply[1]]]
        if a - b != n:
            raise ValueError("net balance mismatch")
        return [
            Flow(
                period=y + "-01-01",
                months=9,
                direction="inflow",
                amount_usd=a,
                fx_supply_usd=s,
            ),
            Flow(period=y + "-01-01", months=9, direction="outflow", amount_usd=b),
        ]
    file = io.BytesIO(raw)
    if raw.startswith(b"PK"):
        with zipfile.ZipFile(file) as z:
            if sum(x.file_size for x in z.infolist()) > 50000000:
                raise ValueError("oversized workbook")
        df = pd.read_excel(file, engine="openpyxl", nrows=50001)
    else:
        df = pd.read_csv(file, nrows=50001)
    df.columns = [str(k).strip().lower() for k in df.columns]
    if "amount_usd_million" in df:
        if "amount_usd" in df:
            raise ValueError("ambiguous scale")
        df["amount_usd"] = df.pop("amount_usd_million").apply(
            lambda n: None if pd.isna(n) else D(str(n)) * 1000000
        )
    if "period" not in df:
        raise ValueError("normalized header required")
    return [
        Flow.model_validate(
            {
                k: (v.date() if isinstance(v, pd.Timestamp) else v)
                for k, v in row.items()
                if not pd.isna(v)
            }
        )
        for row in df.to_dict("records")
    ]


def rates(c, records):
    rows = []
    for r in records:
        if r["Ccy"] not in CODES:
            continue
        v = D(r["Rate"]) / D(r["Nominal"])
        if not v.is_finite() or v <= 0:
            raise ValueError("bad rate")
        rows.append((r["Ccy"], datetime.strptime(r["Date"], "%d.%m.%Y").date(), v))
    if (
        len(rows) != 7
        or {x[0] for x in rows} != CODES
        or len({x[1] for x in rows}) != 1
    ):
        raise ValueError("incomplete FX snapshot")
    with c.cursor() as cur:
        cur.executemany(
            """INSERT INTO cbu_exchange_rates(currency_code,date,official_rate_uzs) VALUES(%s,%s,%s)
 ON CONFLICT(currency_code,date) DO UPDATE SET official_rate_uzs=excluded.official_rate_uzs,fetched_at=now()
 WHERE cbu_exchange_rates.official_rate_uzs<>excluded.official_rate_uzs""",
            rows,
        )
    return rows[0][1]


class Quote(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    corridor: str = Field(pattern="^[A-Z]{2}$")
    provider: str = Field(min_length=1, max_length=120)
    currency_code: str
    send_amount_usd: Literal[200, 500]
    flat_fee_usd: D = Field(ge=0)
    quoted_uzs: D = Field(gt=0)
    captured_at: AwareDatetime


def fees(c, url, items):
    for item in items:
        q = Quote.model_validate(item)
        day = q.captured_at.astimezone(UTC).date()
        r = c.execute(
            "SELECT * FROM cbu_exchange_rates WHERE currency_code=%s AND date BETWEEN %s::date-4 AND %s ORDER BY date DESC LIMIT 1",
            (q.currency_code, day, day),
        ).fetchone()
        if not r or q.captured_at > datetime.now(UTC):
            raise ValueError("invalid quote timestamp or missing reference")
        rate = r["official_rate_uzs"]
        c.execute(
            """INSERT INTO corridor_fee_benchmarks(corridor,provider,send_amount_usd,flat_fee_usd,fx_spread_pct,captured_at,source_url,currency_code,quoted_uzs,reference_uzs,reference_date)
  VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
            (
                q.corridor,
                q.provider,
                q.send_amount_usd,
                q.flat_fee_usd,
                100 * (1 - q.quoted_uzs / rate),
                q.captured_at,
                url,
                q.currency_code,
                q.quoted_uzs,
                rate,
                r["date"],
            ),
        )
