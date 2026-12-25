-- Run as your MySQL administrator. Change the quoted password first.
CREATE DATABASE IF NOT EXISTS lumen_shop CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'lumen_app'@'localhost' IDENTIFIED BY 'REPLACE_WITH_RANDOM_PASSWORD';
GRANT ALL PRIVILEGES ON lumen_shop.* TO 'lumen_app'@'localhost';
