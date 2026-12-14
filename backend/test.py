import io
import json
import os
import secrets

from fastapi.testclient import TestClient

from .api import app
from .etl import ROOT, db, fees, parse, pd

if os.getenv("REMIT_DISPOSABLE_TEST_DB") != "yes":
    raise RuntimeError("Only run in a disposable test database")
client = TestClient(app)


def check(path):
    r = client.get("/api/v1/" + path)
    assert r.status_code == 200, r.text
    return r.json()


examples = {
    k: check(k)
    for k in [
        "flows/summary?timeframe=nine_months",
        "flows/timeseries?start=2026-08-01",
        "corridors/ranking",
        "benchmarks/fees?corridor=RU",
        "flows/summary?timeframe=nine_months&currency=UZS",
        "fx",
    ]
}
assert len(parse((ROOT / "flow-template.csv").read_bytes())) == 2
assert (
    float(
        examples["flows/timeseries?start=2026-08-01"]["data"][-1]["inflow"][
            "yoy_growth_pct"
        ]
    )
    > 4
)
assert (
    check("flows/summary?timeframe=halfyear&channel_type=P2P")["data"]["inflow"][
        "share_pct"
    ]
    == 51.7
)
assert float(next(iter(examples.values()))["data"]["net_balance_usd"]) == 13200000000
assert len(check("flows/timeseries")["data"]) == 93
assert len(check("flows/timeseries?timeframe=annual&series=WDI")["data"]) == 21
assert len(check("fx")) == 7
assert check("corridors/ranking")["data"][0]["corridor_country"] == "KZ"
assert (
    len(
        check("corridors/ranking?direction=outflow&timeframe=annual&period=2014-01-01")[
            "data"
        ]
    )
    == 36
)
assert (
    check("flows/summary?timeframe=annual&corridor=RU&end=2014-01-01")["data"][
        "net_balance_usd"
    ]
    == 4924700000
)
assert check("flows/summary")["data"]["net_balance"] is None
assert (
    check("flows/summary?currency=UZS&end=2019-02-01")["data"]["inflow"]["amount"]
    is None
)
assert client.get("/api/v1/benchmarks/fees?send_amount_usd=300").status_code == 422
assert client.post("/api/v1/admin/imports").status_code in (401, 403)
os.environ["ADMIN_TOKEN"] = secrets.token_hex(32)
headers = {"Authorization": "Bearer " + os.environ["ADMIN_TOKEN"]}
file = io.BytesIO()
pd.DataFrame(
    [
        {
            "period": "2025-03-01",
            "direction": "inflow",
            "months": 1,
            "amount_usd_million": 1,
        }
    ]
).to_excel(file, index=False)
assert parse(file.getvalue())[0].amount_usd == 1000000
url = "/api/v1/admin/imports"
r = client.post(
    url,
    headers=headers,
    params={"source_url": "https://cbu.uz/test", "source_release_date": "2025-04-30"},
    files={"file": ("test.xlsx", file.getvalue())},
)
assert r.status_code == 200, r.text
for expected in [1, 0]:
    assert (
        client.post(
            url + "/" + r.json()["digest"] + "/approve", headers=headers
        ).json()["inserted"]
        == expected
    )
with db() as c:
    fees(
        c,
        "https://example.invalid",
        [
            {
                "corridor": "US",
                "provider": "Synthetic",
                "currency_code": "USD",
                "send_amount_usd": x,
                "flat_fee_usd": 2,
                "quoted_uzs": "11702.9682",
                "captured_at": "2026-09-30T12:00:00Z",
            }
            for x in [200, 500]
        ],
    )
assert float(check("benchmarks/fees?corridor=US")["data"][0]["total_cost_pct"]) == 2
assert (
    float(
        check("benchmarks/fees?corridor=US&send_amount_usd=500")["data"][0][
            "total_cost_pct"
        ]
    )
    == 1.4
)
assert (
    float(check("flows/summary?currency=UZS")["data"]["inflow"]["amount"])
    == 22743950320000
)
(ROOT / "openapi.json").write_text(json.dumps(app.openapi(), indent=2))
(ROOT / "responses.json").write_text(json.dumps(examples, indent=2))
print("OK")
