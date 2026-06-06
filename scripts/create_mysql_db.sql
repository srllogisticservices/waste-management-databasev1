-- Run as MySQL admin to prepare production database
-- Default app password below must match DB_PASSWORD in .env
-- On Windows, prefer: .\scripts\setup_mysql.ps1 -RootPassword "YOUR_ROOT_PASSWORD"

CREATE DATABASE IF NOT EXISTS waste_management_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'wmdb_user'@'localhost' IDENTIFIED BY 'EcdWmdb2026!';
GRANT ALL PRIVILEGES ON waste_management_db.* TO 'wmdb_user'@'localhost';
FLUSH PRIVILEGES;
