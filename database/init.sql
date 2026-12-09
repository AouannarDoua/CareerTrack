-- =========================================================================
-- CareerTrack — MySQL 8 initialisation
-- Creates the main database, the test database and the application user.
--
-- Run it as an administrator (root), for example:
--   mysql -u root -p < database/init.sql
--
-- IMPORTANT: replace 'replace_with_password' below with your own strong
-- password BEFORE running the script, and put the same value in .env
-- (MYSQL_PASSWORD). The tables themselves are created by the migrations
-- (flask db upgrade), not by this script.
-- =========================================================================

CREATE DATABASE IF NOT EXISTS careertrack
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

-- Optional: separate database used by the automated tests (TEST_DATABASE_URL)
CREATE DATABASE IF NOT EXISTS careertrack_test
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'careertrack_user'@'localhost' IDENTIFIED BY 'replace_with_password';

GRANT ALL PRIVILEGES ON careertrack.* TO 'careertrack_user'@'localhost';
GRANT ALL PRIVILEGES ON careertrack_test.* TO 'careertrack_user'@'localhost';

FLUSH PRIVILEGES;
