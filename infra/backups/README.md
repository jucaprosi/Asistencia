# Procedimiento de Backup Cifrado y Restauración (RNF-15, S-08)

`¤infra-hibrida`
`¤¤devops-engineer`

## 1. Alcance
Este directorio contiene las herramientas de respaldo y recuperación ante desastres para el despliegue productivo del agente Glamping Imbabura en el servidor propio. Cumple con:
- **RNF-15 (Durabilidad y PITR ≥ 7 días):** Respaldos diarios automatizados con rotación de 7 días y prueba obligatoria de restauración por fase.
- **S-08 (Servidor Contable y Aislamiento):** Cifrado en reposo simétrico (AES-256-CBC con PBKDF2 y 100.000 iteraciones) sin almacenar claves ni credenciales en el repositorio (`INV_SIN_SECRETOS_EN_REPO`).

## 2. Generación de Respaldo (`backup.sh`)
La clave de cifrado vive en Secret Manager, nunca en el repositorio, y llega al guion por la variable de entorno `BACKUP_ENCRYPTION_KEY` (preferida: un argumento queda visible en la lista de procesos) o como segundo argumento. Ningún guion tiene clave por defecto: sin clave, no hacen nada y salen con error. Dentro de los guiones la clave llega a `openssl` por el entorno (`-pass env:`), nunca como argumento.
```bash
# Ejecutar respaldo cifrado en la ruta designada (la clave se lee de Secret Manager)
export BACKUP_ENCRYPTION_KEY="$(gcloud secrets versions access latest --secret=NOMBRE_DEL_SECRETO)"
export DATABASE_URL="..."   # desde el gestor de secretos del servidor
./infra/backups/backup.sh /var/backups/glamping
```
Salida:
- `dump_glamping_YYYYMMDD_HHMMSSZ.sql.enc`: Archivo cifrado con AES-256.
- `dump_glamping_YYYYMMDD_HHMMSSZ.sql.enc.sha256`: Hash criptográfico para verificación de integridad.

## 3. Restauración de Respaldo (`restaurar.sh`)
```bash
# Validar hash, descifrar y restaurar en PostgreSQL (BACKUP_ENCRYPTION_KEY y DATABASE_URL ya exportadas)
./infra/backups/restaurar.sh /var/backups/glamping/dump_glamping_YYYYMMDD_HHMMSSZ.sql.enc
```

## 4. Rotación y regla de restauración
- Las copias no se editan: se generan una vez y solo se leen o se borran.
- Las copias cifradas caducan a los 7 días: `backup.sh` borra de su destino las que superan 7 días y, con cada una, su `.sha256`; ningún otro archivo.
- Si la instancia ya existe, la retención se aplica con `gcloud sql instances patch <instancia> --retained-backups-count=7 --retained-transaction-log-days=7`, por brief a Antigravity; T-610 guarda la evidencia.
- Tras restaurar una copia, y antes de atender, se vuelven a aplicar los borrados hechos después de la fecha de la copia: las supresiones atendidas a pedido del titular (criptoborrado) y las purgas por plazo de retención. Es decir, se repiten los borrados antes de atender.

## 5. Registro de Ensayos de Recuperación
Conforme a `RNF-15`, cada hito de producción documenta la prueba de restauración en `governance/artefactos/`.

## 6. Fallos: el respaldo falla cerrado
Los dos guiones salen con código distinto de cero, sin anunciar éxito:
- `backup.sh`: sin clave, sin `pg_dump`, sin `DATABASE_URL`, o si `pg_dump` u `openssl` fallan. No hay volcado de sustitución: si no hay base, no hay copia, y no queda ningún archivo de copia a medias.
- `restaurar.sh`: sin clave, sin `psql`, sin `DATABASE_URL` (se comprueba antes de descifrar), si el archivo no existe, si el hash o el descifrado fallan, o si `psql` encuentra un error (`-v ON_ERROR_STOP=1`). Solo anuncia éxito cuando la restauración terminó bien.
- El volcado en claro y el archivo descifrado se crean con permisos solo para su dueño (`umask 077`) y se borran al salir también si algo falla (`trap`).
- Ningún mensaje imprime la clave ni `DATABASE_URL`.

## 7. Procedimiento de la clave expuesta
La antigua frase por defecto de los guiones se trata como expuesta: el repositorio es público y sigue en el historial. El propietario ejecuta estos pasos, en este orden:
1. Localizar todas las copias (disco local, buckets y equipos de quien haya hecho respaldos) y anotar dónde estaban.
2. De cada copia que haga falta conservar, volver a cifrar una nueva con una clave nueva guardada en Secret Manager, nunca en el repositorio, sin tocar la antigua.
3. Comprobar que la copia nueva se restaura en una base vacía y aparte, con `restaurar.sh` terminado en código 0, y solo entonces borrar la antigua. Las que no haga falta conservar se pueden borrar sin copia nueva. Si la restauración falla, la antigua no se borra.
4. Dejar registro con fecha, responsable y resultado, sin claves.

El historial de git no se reescribe. Este documento no escribe la clave antigua ni la nueva.

## 8. Registro de la búsqueda de copias (2026-12-02)
Búsqueda del CTO, con fecha 2026-12-02:
- En todo C:, en Z: y en el historial de git no se hallaron archivos `dump_glamping_*` ni `.enc`.
- No existe `/var/backups/glamping`.
- Ningún flujo (arnés, pruebas ni Cloud Build) ejecuta `backup.sh`.
- Cloud SQL lo respalda Google con sus propias claves.
- Docker no se revisó por estar apagado.

El propietario liberó el paquete ese día. Desde que T-500 quede sellada, los guiones no aceptan la frase por defecto como valor implícito; la clave nueva va en Secret Manager.

---

© 2026 Juan Carlos Proaño. Todos los derechos reservados.
