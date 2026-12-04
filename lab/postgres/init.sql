-- Copyright (c) 2026 Code Infinity
-- SPDX-License-Identifier: MPL-2.0
--
-- Runs once, on the first start of an empty tina4-lab-postgres-data volume.
-- POSTGRES_DB already created tina4_py. The rest, and why each exists:
--   tina4_php tina4_rb tina4_node  one database per framework (CI's TINA4_TEST_PG_DB
--                                  per repo), so four suites can run at once
--   tina4_analytics tina4_rb2      the two-database routing tests (TINA4_TEST_PG_DB_2)
--   tina4                          PHP tests that name their own database
--   tina4_odbc                     the ODBC DSN's database. Created LAST: the
--                                  healthcheck waits for it, so "healthy" means
--                                  every database above exists.
CREATE DATABASE tina4_php;
CREATE DATABASE tina4_rb;
CREATE DATABASE tina4_node;
CREATE DATABASE tina4_analytics;
CREATE DATABASE tina4_rb2;
CREATE DATABASE tina4;
CREATE DATABASE tina4_odbc;
