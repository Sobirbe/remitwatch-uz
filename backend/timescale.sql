CREATE EXTENSION IF NOT EXISTS timescaledb;
SELECT create_hypertable('cbu_exchange_rates', by_range('date', INTERVAL '365 days'), if_not_exists=>true);
