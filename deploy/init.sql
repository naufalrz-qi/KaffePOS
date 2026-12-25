-- Dijalankan service db-init setiap `docker compose up`; aman diulang, juga sesudah restore di server baru.
IF DB_ID('kaffepos') IS NULL CREATE DATABASE kaffepos;
GO
-- Bawaan edisi Express membuka-tutup database sendiri (lambat). SIMPLE: log tidak menumpuk, karena backup-nya selalu penuh.
ALTER DATABASE kaffepos SET AUTO_CLOSE OFF, RECOVERY SIMPLE;
IF (SELECT is_read_committed_snapshot_on FROM sys.databases WHERE name = 'kaffepos') = 0
    ALTER DATABASE kaffepos SET READ_COMMITTED_SNAPSHOT ON WITH ROLLBACK IMMEDIATE;
GO
-- Login aplikasi hanya berkuasa di database ini. Password-nya mengikuti DB_PASSWORD di .env.
IF SUSER_ID('kaffepos') IS NULL CREATE LOGIN kaffepos WITH PASSWORD = '$(DB_PASSWORD)';
ELSE ALTER LOGIN kaffepos WITH PASSWORD = '$(DB_PASSWORD)';
GO
USE kaffepos;
IF USER_ID('kaffepos') IS NULL CREATE USER kaffepos FOR LOGIN kaffepos;
ELSE ALTER USER kaffepos WITH LOGIN = kaffepos;
ALTER ROLE db_owner ADD MEMBER kaffepos;
GO
