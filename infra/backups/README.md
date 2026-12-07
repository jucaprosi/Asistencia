# Procedimiento de Backup Cifrado y Restauración (RNF-15, S-08)

`¤infra-hibrida`
`¤¤devops-engineer`

## 1. Alcance
Este directorio contiene las herramientas de respaldo y recuperación ante desastres para el despliegue productivo del agente Glamping Imbabura en el servidor propio. Cumple con:
- **RNF-15 (Durabilidad y PITR ≥ 7 días):** Respaldos diarios automatizados con rotación de 7 días y prueba obligatoria de restauración por fase.
- **S-08 (Servidor Contable y Aislamiento):** Cifrado en reposo simétrico (AES-256-CBC con PBKDF2 y 100.000 iteraciones) sin almacenar claves ni credenciales en el repositorio (`INV_SIN_SECRETOS_EN_REPO`).

## 2. Generación de Respaldo (`backup.sh`)
```bash
# Ejecutar respaldo cifrado en la ruta designada
./infra/backups/backup.sh /var/backups/glamping "clave_secreta_segura"
```
Salida:
- `dump_glamping_YYYYMMDD_HHMMSSZ.sql.enc`: Archivo cifrado con AES-256.
- `dump_glamping_YYYYMMDD_HHMMSSZ.sql.enc.sha256`: Hash criptográfico para verificación de integridad.

## 3. Restauración de Respaldo (`restaurar.sh`)
```bash
# Validar hash, descifrar y restaurar en PostgreSQL
./infra/backups/restaurar.sh /var/backups/glamping/dump_glamping_YYYYMMDD_HHMMSSZ.sql.enc "clave_secreta_segura"
```

## 4. Rotación y regla de restauración
- Las copias no se editan: se generan una vez y solo se leen o se borran.
- Las copias cifradas caducan a los 7 días: `backup.sh` borra de su destino las que superan 7 días y, con cada una, su `.sha256`; ningún otro archivo.
- Si la instancia ya existe, la retención se aplica con `gcloud sql instances patch <instancia> --retained-backups-count=7 --retained-transaction-log-days=7`, por brief a Antigravity; T-610 guarda la evidencia.
- Tras restaurar una copia, y antes de atender, se vuelven a aplicar los borrados hechos después de la fecha de la copia: las supresiones atendidas a pedido del titular (criptoborrado) y las purgas por plazo de retención. Es decir, se repiten los borrados antes de atender.

## 5. Registro de Ensayos de Recuperación
Conforme a `RNF-15`, cada hito de producción documenta la prueba de restauración en `governance/artefactos/`.

---

© 2026 Juan Carlos Proaño. Todos los derechos reservados.
