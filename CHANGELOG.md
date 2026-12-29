# Changelog

All notable changes to kathavan-api. Dates are release dates (IST).

## 2.15.0 - 2026-12-10

- Search can now filter by language (`/v1/search?q=...&language=or`).
- Series pages return `stream_base` built from the CDN setting.
- Web player shell: Hindi strings reviewed.

## 2.14.0 - 2026-11-27

- New `/v1/series/<id>` endpoint.
- Catalogue page size can be set with `KATHAVAN_PAGE_SIZE`.

## 2.13.2 - 2026-11-06

- Fix: `/healthz` returned the wrong version inside release folders.
