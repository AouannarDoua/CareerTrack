#!/bin/bash
# =============================================================================
# Executed ONCE by the official MySQL image, only when the data volume is empty.
# It creates the separate test database and grants it to the application user.
# It creates no table: the schema is owned exclusively by the Flask-Migrate
# migrations (no conflict between SQL scripts and migrations).
# =============================================================================
set -euo pipefail

TEST_DB="${MYSQL_TEST_DATABASE:-careertrack_test}"

mysql --protocol=socket -uroot -p"${MYSQL_ROOT_PASSWORD}" <<-EOSQL
	CREATE DATABASE IF NOT EXISTS \`${TEST_DB}\` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
	GRANT ALL PRIVILEGES ON \`${TEST_DB}\`.* TO '${MYSQL_USER}'@'%';
	FLUSH PRIVILEGES;
EOSQL

echo "[mysql-init] Test database '${TEST_DB}' ready for user '${MYSQL_USER}'."
