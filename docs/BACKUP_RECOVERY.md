# Database Backup & Recovery Procedures

## 1. Automated / Manual Backup (PostgreSQL)

### Linux / macOS
```bash
pg_dump -h localhost -U postgres -d rhds_central -F p -f rhds_central_$(date +%Y%m%d).sql
```

### Windows (PowerShell)
```powershell
.\database\backup_restore.ps1 -Action backup -DbName rhds_central -FilePath .\backups\rhds_central.sql
```

## 2. Database Recovery

```bash
psql -h localhost -U postgres -d rhds_central -f rhds_central_backup.sql
```
Or on Windows:
```powershell
.\database\backup_restore.ps1 -Action restore -DbName rhds_central -FilePath .\backups\rhds_central.sql
```

## 3. Distributed Resilience
- Because each participating hospital maintains its own local PostgreSQL database, a temporary Central outage does not halt hospital operations.
- Once Central is restored, local hospital nodes flush queued `synchronization_queue` entries using idempotency keys without data loss.
