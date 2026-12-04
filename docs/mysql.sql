-- Ejecutar como administrador en MySQL Workbench. Cambiar CAMBIAR_CLAVE.
CREATE DATABASE IF NOT EXISTS soporteti CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'soporteti'@'localhost' IDENTIFIED BY 'CAMBIAR_CLAVE';
GRANT ALL PRIVILEGES ON soporteti.* TO 'soporteti'@'localhost';
GRANT ALL PRIVILEGES ON test_soporteti.* TO 'soporteti'@'localhost';
-- Si la cuenta ya existía, usar su contraseña real; este script no la modifica.
