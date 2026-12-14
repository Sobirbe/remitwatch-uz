import calendar
import os
import secrets
from datetime import date, timedelta
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, UploadFile
from fastapi.security import HTTPBearer
from fastapi.staticfiles import StaticFiles
from psycopg.types.json import Jsonb

from .etl import ROOT, db, digest, parse, payload, publish

app = FastAPI(title="RemitWatch UZ", version="1.0")
api = APIRouter(prefix="/api/v1")
Currency = Literal["USD", "UZS", "EUR", "GBP", "RUB", "KZT", "KRW", "TRY"]
Direction = Literal["inflow", "outflow"]
Country = Annotated[str, Query(pattern="^[A-Z]{2}$")]
Timeframe = Literal["monthly", "quarterly", "halfyear", "nine_months", "annual"]


def size(t):
    return {
        "monthly": 1,
        "quarterly": 3,
        "halfyear": 6,
        "nine_months": 9,
        "annual": 12,
    }[t]


def factor(c, end, ccy):
    if ccy == "USD":
        return Decimal(1), None
    r = c.execute(
        """SELECT date,max(official_rate_uzs) FILTER(WHERE currency_code='USD') usd,
 max(official_rate_uzs) FILTER(WHERE currency_code=%s) other FROM cbu_exchange_rates
 WHERE date BETWEEN %s AND %s GROUP BY date HAVING count(*) FILTER(WHERE currency_code='USD')>0
 AND (%s='UZS' OR count(*) FILTER(WHERE currency_code=%s)>0) ORDER BY date DESC LIMIT 1""",
        (ccy, end - timedelta(days=4), end, ccy, ccy),
    ).fetchone()
    return (
        (r["usd"] / (1 if ccy == "UZS" else r["other"]), r["date"])
        if r
        else (None, None)
    )


def records(
    timeframe: Timeframe = "monthly",
    direction: Direction | None = None,
    corridor: Country | None = None,
    currency: Currency = "USD",
    series: Literal["CBU", "WDI"] = "CBU",
    start: date | None = None,
    end: date | None = None,
    region_uz: str = "ALL",
    channel_type: Literal["ALL", "P2P", "MTO", "SWIFT"] = "ALL",
):
    if start and end and start > end:
        raise HTTPException(422, "Invalid date range")
    with db() as c:
        rows = c.execute(
            """SELECT f.*,r.source_url FROM current_flows f JOIN releases r ON f.release_id=r.id
  WHERE series=%s AND months=%s AND corridor_country=%s AND region_uz=%s AND channel_type=%s
  AND period BETWEEN %s AND %s ORDER BY period,direction""",
            (
                series,
                size(timeframe),
                corridor or "ALL",
                region_uz,
                channel_type,
                start.replace(year=start.year - 1, day=1)
                if start and start.year > 1
                else date.min,
                end or date.max,
            ),
        ).fetchall()
        times = {}
        for x in rows:
            p = x["period"]
            if p not in times:
                mo = p.month + x["months"] - 1
                last = date(p.year, mo, calendar.monthrange(p.year, mo)[1])
                rate, stamp = factor(c, last, currency)
                times[p] = {
                    "period": p,
                    "period_end": last,
                    "fx_date": stamp,
                    "conversion_rate": rate,
                }
            t = times[p]
            v = x["amount_usd"]
            t[x["direction"]] = {
                "amount_usd": v,
                "amount": round(v * t["conversion_rate"], 2)
                if v is not None and t["conversion_rate"]
                else None,
                "share_pct": x["share_pct"],
                "yoy_growth_pct": x["yoy_growth_pct"],
                "source": x["source_url"],
                "released": x["source_release_date"],
            }
            if x["fx_supply_usd"] and v is not None:
                t["fx_supply_share"] = round(v * 100 / x["fx_supply_usd"], 4)
        for p, t in times.items():
            old = times.get(p.replace(year=p.year - 1), {}) if p.year > 1 else {}
            for side in ["inflow", "outflow"]:
                if side not in t:
                    continue
                prior = old.get(side, {}).get("amount_usd")
                if prior and t[side]["amount_usd"] is not None:
                    t[side]["yoy_growth_pct"] = round(
                        100 * (t[side]["amount_usd"] / prior - 1), 4
                    )
            a, b = [t.get(k, {}).get("amount_usd") for k in ("inflow", "outflow")]
            t["net_balance_usd"] = a - b if a is not None and b is not None else None
            t["net_balance"] = (
                round((a - b) * t["conversion_rate"], 2)
                if t["net_balance_usd"] is not None and t["conversion_rate"]
                else None
            )
            if direction:
                t.pop("outflow" if direction == "inflow" else "inflow", None)
        return {
            "series": series,
            "timeframe": timeframe,
            "currency": currency,
            "corridor": corridor or "ALL",
            "data": [
                t
                for t in times.values()
                if (not start or t["period"] >= start)
                and (not direction or direction in t)
            ],
        }


@api.get("/flows/timeseries")
def timeseries(result: Annotated[dict, Depends(records)]):
    return result


@api.get("/flows/summary")
def summary(result: Annotated[dict, Depends(records)]):
    if not result["data"]:
        raise HTTPException(404, "No matched observations")
    return {**result, "data": result["data"][-1]}


@api.get("/corridors/ranking")
def ranking(
    timeframe: Timeframe = "halfyear",
    direction: Direction = "inflow",
    period: date | None = None,
    currency: Currency = "USD",
    corridor: Country | None = None,
):
    with db() as c:
        rows = c.execute(
            """SELECT period,corridor_country,amount_usd,share_pct,source_url FROM current_flows f JOIN releases r ON r.id=f.release_id
  WHERE series='CBU' AND months=%s AND direction=%s AND channel_type='ALL' AND region_uz='ALL' AND corridor_country NOT IN ('ALL','EU')
  AND amount_usd IS NOT NULL AND (%s::date IS NULL OR period=%s) ORDER BY period DESC,amount_usd DESC""",
            (size(timeframe), direction, period, period),
        ).fetchall()
        if not rows:
            return {"data": []}
        p = rows[0]["period"]
        mo = p.month + size(timeframe) - 1
        rate, stamp = factor(
            c, date(p.year, mo, calendar.monthrange(p.year, mo)[1]), currency
        )
        return {
            "period": p,
            "currency": currency,
            "fx_date": stamp,
            "coverage": "selected countries only",
            "data": [
                dict(
                    x, rank=i, amount=round(x["amount_usd"] * rate, 2) if rate else None
                )
                for i, x in enumerate(rows, 1)
                if x["period"] == p
                and (not corridor or corridor == x["corridor_country"])
            ],
        }


@api.get("/benchmarks/fees")
def benchmarks(
    corridor: Country | None = None,
    currency: Currency | None = None,
    send_amount_usd: int = 200,
    limit: int = Query(100, ge=1, le=1000),
):
    if send_amount_usd not in (200, 500):
        raise HTTPException(422, "Use 200 or 500")
    with db() as c:
        return {
            "data": c.execute(
                """SELECT * FROM corridor_fee_benchmarks WHERE corridor=coalesce(%s,corridor) AND currency_code=coalesce(%s,currency_code) AND send_amount_usd=%s ORDER BY captured_at DESC,total_cost_pct LIMIT %s""",
                (corridor, currency, send_amount_usd, limit),
            ).fetchall()
        }


@api.get("/fx")
def fx():
    with db() as c:
        return c.execute(
            "SELECT DISTINCT ON(currency_code) * FROM cbu_exchange_rates ORDER BY currency_code,date DESC"
        ).fetchall()


def admin(auth: Annotated[object, Depends(HTTPBearer())]):
    secret = os.getenv("ADMIN_TOKEN", "")
    if len(secret) < 32 or not secrets.compare_digest(auth.credentials, secret):
        raise HTTPException(403, "Disabled or invalid credential")


@api.post("/admin/imports", dependencies=[Depends(admin)])
def stage(file: UploadFile, source_url: str, source_release_date: date):
    if not source_url.startswith("https://cbu.uz/"):
        raise HTTPException(422, "CBU URL required")
    try:
        rows = parse(file.file.read(12000001))
        if any(x.series != "CBU" for x in rows):
            raise ValueError()
        p = payload(rows, source_url, source_release_date)
    except Exception as exc:
        raise HTTPException(
            422, "Unsupported or invalid release. Check the template."
        ) from exc
    with db() as c:
        c.execute(
            "INSERT INTO import_queue(digest,payload) VALUES(%s,%s) ON CONFLICT DO NOTHING",
            (digest(p), Jsonb(p)),
        )
    return {"digest": digest(p), "count": len(rows), "preview": p["rows"][:10]}


@api.get("/admin/imports/{key}", dependencies=[Depends(admin)])
def inspect_import(key: str):
    with db() as c:
        row = c.execute("SELECT * FROM import_queue WHERE digest=%s", (key,)).fetchone()
        if not row:
            raise HTTPException(404)
        return row


@api.post("/admin/imports/{key}/approve", dependencies=[Depends(admin)])
def approve(key: str):
    with db() as c:
        row = c.execute(
            "SELECT payload FROM import_queue WHERE digest=%s FOR UPDATE", (key,)
        ).fetchone()
        if not row:
            raise HTTPException(404)
        n = publish(c, row["payload"])
        c.execute(
            "UPDATE import_queue SET approved_at=coalesce(approved_at,now()) WHERE digest=%s",
            (key,),
        )
        return {"inserted": n}


app.include_router(api)
app.mount("/", StaticFiles(directory=ROOT.parent / "site", html=True), name="site")
