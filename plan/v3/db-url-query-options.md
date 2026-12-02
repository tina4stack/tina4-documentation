# Database URL query options and the migration engine (ADR-0113, 3.13.169)

**Outcome:** a database URL's query string is connection options in all four
frameworks: never part of the database name, never dropped, each provider
honours its keys or refuses the URL before connecting. `migrate()` reads the
engine from the adapter's canonical engine name, so a wrapped adapter gets its
own engine's DDL. Issues: tina4-nodejs#227, tina4-nodejs#229.

## Scope
- [x] ADR-0113, `fixtures/database_url_options_contract.json`, migrations invariant `engine-ddl-through-the-public-factory`
- [x] Python: tina4-python#346
- [x] PHP: tina4-php#403
- [x] Ruby: tina4-ruby#201
- [x] Node: tina4-nodejs#249

## Parity
| Fault | Python | PHP | Ruby | Node |
|---|---|---|---|---|
| #227 class-name engine detection under a wrapper | not present (`get_database_type`) | not present (unwrap + `instanceof`; now `getDatabaseType()`) | not present (`get_database_type`) | **fixed** |
| query string in the database name | not present | not present | **fixed** (mssql) | **fixed** (mssql, firebird) |
| query string dropped | **fixed** (pg, mysql, mssql) | **fixed** (pg, mysql, mssql) | **fixed** (mysql; pg already passed libpq the URL) | **fixed** (pg, mysql, mssql; firebird charset never reached node-firebird) |

## Tests (real lab PostgreSQL 16, MySQL 8, SQL Server 2022, Firebird 5; no mocks)
- [x] the 11 `database_url_options_contract.json` cases in all four, each proved red by mutation
- [x] `tracking_table_uses_engine_ddl_through_the_public_factory` in all four migration contract suites

## Bugs
- [x] Node: `migrate()` SQLite DDL on every non-SQLite engine from the published bundle (#227)
- [x] Node: mssql/firebird database name carried the query (#229)
- [x] All four: postgres/mysql/mssql query dropped (#229)
- [x] Node: firebird charset passed as `charset`, which node-firebird ignores (it reads `encoding`)
- [ ] Node AutoCrud POST reads the engine from `constructor.name` on the wrapped adapter (same fault class as #227); not changed in this release, noted for the next

## Status: Complete
