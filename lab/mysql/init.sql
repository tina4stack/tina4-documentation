-- Copyright (c) 2026 Code Infinity
-- SPDX-License-Identifier: MPL-2.0
--
-- Runs once, on the first start of an empty tina4-lab-mysql-data volume.
-- MYSQL_DATABASE already created tina4_test (CI's database, shared by all four).
--   tina4                         CI's "additional MySQL database"
--   tina4_test_<fw>               one per framework, so four suites can run at once.
--                                 tina4_test_node is created LAST: the healthcheck
--                                 waits for it.
CREATE DATABASE IF NOT EXISTS tina4;
CREATE DATABASE IF NOT EXISTS tina4_test_py;
CREATE DATABASE IF NOT EXISTS tina4_test_php;
CREATE DATABASE IF NOT EXISTS tina4_test_rb;
GRANT ALL PRIVILEGES ON tina4.* TO 'tina4'@'%';
GRANT ALL PRIVILEGES ON tina4_test_py.* TO 'tina4'@'%';
GRANT ALL PRIVILEGES ON tina4_test_php.* TO 'tina4'@'%';
GRANT ALL PRIVILEGES ON tina4_test_rb.* TO 'tina4'@'%';
GRANT ALL PRIVILEGES ON tina4_test_node.* TO 'tina4'@'%';
CREATE DATABASE IF NOT EXISTS tina4_test_node;
FLUSH PRIVILEGES;
