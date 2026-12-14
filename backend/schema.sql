-- PostgreSQL 15+. Install in an empty application database.
BEGIN;
CREATE TABLE IF NOT EXISTS releases (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 source_url text NOT NULL CHECK(source_url LIKE 'https://%'),
 source_release_date date,
 digest text NOT NULL UNIQUE,
 registered_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS remittance_macro_flows (
 period date NOT NULL CHECK(extract(day from period)=1),
 months smallint NOT NULL CHECK(months IN (1,3,6,9,12)),
 series text NOT NULL CHECK(series IN ('CBU','WDI')),
 direction text NOT NULL CHECK(direction IN ('inflow','outflow')),
 corridor_country text NOT NULL DEFAULT 'ALL' CHECK(corridor_country ~ '^([A-Z]{2}|ALL)$'),
 region_uz text NOT NULL DEFAULT 'ALL',
 channel_type text NOT NULL DEFAULT 'ALL' CHECK(channel_type IN ('ALL','P2P','MTO','SWIFT')),
 amount_usd numeric(24,4) CHECK(amount_usd>=0 AND amount_usd<'Infinity'),
 share_pct numeric(10,5) CHECK(share_pct BETWEEN 0 AND 100),
 yoy_growth_pct numeric(20,6),
 fx_supply_usd numeric(24,4) CHECK(fx_supply_usd IS NULL OR fx_supply_usd>0 AND direction='inflow' AND corridor_country='ALL' AND channel_type='ALL' AND region_uz='ALL'),
 source_release_date date,
 release_id bigint NOT NULL REFERENCES releases,
 CHECK(amount_usd IS NOT NULL OR share_pct IS NOT NULL),
 PRIMARY KEY(period,months,series,direction,corridor_country,region_uz,channel_type,release_id)
);
CREATE INDEX IF NOT EXISTS macro_lookup ON remittance_macro_flows(series,months,period,release_id DESC);
CREATE OR REPLACE VIEW current_flows AS
 SELECT DISTINCT ON(period,months,series,direction,corridor_country,region_uz,channel_type) *
 FROM remittance_macro_flows ORDER BY period,months,series,direction,corridor_country,region_uz,channel_type,source_release_date DESC NULLS LAST,release_id DESC;
CREATE TABLE IF NOT EXISTS cbu_exchange_rates (
 currency_code text NOT NULL CHECK(currency_code IN ('USD','RUB','EUR','GBP','KZT','KRW','TRY')),
 date date NOT NULL,
 official_rate_uzs numeric(24,10) NOT NULL CHECK(official_rate_uzs>0 AND official_rate_uzs<'Infinity'),
 fetched_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(currency_code,date)
);
CREATE TABLE IF NOT EXISTS corridor_fee_benchmarks (
 corridor text NOT NULL CHECK(corridor ~ '^[A-Z]{2}$'),
 provider text NOT NULL,
 send_amount_usd integer NOT NULL CHECK(send_amount_usd IN (200,500)),
 flat_fee_usd numeric(16,6) NOT NULL CHECK(flat_fee_usd>=0 AND flat_fee_usd<'Infinity'),
 fx_spread_pct numeric(16,8) NOT NULL CHECK(fx_spread_pct<100 AND fx_spread_pct>'-Infinity'),
 total_cost_pct numeric(18,8) GENERATED ALWAYS AS (flat_fee_usd*100/send_amount_usd+fx_spread_pct) STORED,
 captured_at timestamptz NOT NULL,
 source_url text NOT NULL,
 currency_code text NOT NULL,
 quoted_uzs numeric(24,10) NOT NULL CHECK(quoted_uzs>0),
 reference_uzs numeric(24,10) NOT NULL CHECK(reference_uzs>0),
 reference_date date NOT NULL,
 PRIMARY KEY(corridor,provider,send_amount_usd,captured_at)
);
CREATE TABLE IF NOT EXISTS import_queue (
 digest text PRIMARY KEY, payload jsonb NOT NULL, created_at timestamptz DEFAULT now(), approved_at timestamptz
);
COMMIT;
