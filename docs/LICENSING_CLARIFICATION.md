# Request for written clarification: report-derived remittance statistics

**Status:** drafted, not sent (tracked in `data/licensing_clarification.json`; the open-data catalogue displays that status). To be sent by the maintainer to the Central Bank of the Republic of Uzbekistan. Contact details to be supplied by the maintainer.

## Draft

Subject: Request for written clarification on reuse of statistics published in CBU reports and presentations

Dear colleagues,

RemitWatch UZ (https://remitwatch-uz.fly.dev/) is an independent research platform that tracks cross-border remittances to and from Uzbekistan. It is not an official publication of the Central Bank and does not claim endorsement. The platform reuses officially designated open datasets in line with the applicable open-data rules, and it also extracts remittance statistics from CBU reports, presentations and press materials (monthly cross-border inflows, annual and half-year flows by country, channel shares, and nine-month and half-year totals). Each value is published with a link to the source document and page.

For those report-derived statistics we would be grateful for written confirmation on the following points:

1. Whether statistics published in CBU reports, presentations and press materials may be extracted and redistributed as machine-readable tables (CSV, Excel, JSON) with attribution to the Central Bank of Uzbekistan.
2. Whether derived indicators, projections and visualisations built on those statistics may be published, provided they are labelled as RemitWatch UZ's own work.
3. The attribution wording the Central Bank prefers.
4. Whether automated, low-frequency retrieval of the publicly available documents and exchange-rate publications (a few requests per day, with identification of the retrieving agent) is acceptable, and whether a preferred access route exists.
5. Whether any of these statistics are excluded from reuse, or are subject to a specific licence or open-data designation we should cite.
6. A contact point for notifying corrections, revisions or withdrawal requests.

We will record your reply in the dataset metadata and apply it to the platform. Until a reply is received, the platform continues to publish with source attribution under the terms in LICENSING.md.

Sincerely,
Sobir Shukurov, maintainer, RemitWatch UZ (ORCID 0000-0002-2561-3589)

## After sending or receiving a reply

Edit `data/licensing_clarification.json`: set `status` to `sent` with `sent_date` and `reference`, and later to `answered` with `response_date` and `response_summary`. The build refuses a `sent` or `answered` status without those fields, so the catalogue cannot claim a response that was not recorded.
