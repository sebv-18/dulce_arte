# Guía Rápida de Defensa Oral y Práctica (5 Minutos)

**Estructura oficial de la evaluación individual (Pauta pág. 8):**
1. **1:00** — Demostración funcional
2. **1:30** — Arquitectura y seguridad AWS
3. **0:30** — SAST, DAST y monitoreo
4. **2:00** — Dos preguntas técnicas orales (de bloques distintos: 5 pts concepto + 5 pts aplicación en tu proyecto)

---

## Guion Cronometrado (3:00 Práctico)

### Minuto 0:00 – 1:00 | Demostración funcional
1. Abre la web desplegada de **Dulce Arte** (ten las pestañas ya abiertas + DevTools `Network` abierto).
2. Inicia sesión (muestra que `/login/` + `/api/token/` emite JWT y guarda el token).
3. Crea un pedido desde el cotizador/carrito (`POST /api/pedidos/`) o avanza un pedido en `/panel/` (`POST /api/pedidos/{id}/cambiar_estado/`).
4. Muestra en **DevTools → Network** el código `201`/`200` y el JSON de respuesta, y refresca la página / consulta el rastreador (`GET /api/pedidos/rastreo/?codigo=...`) o RDS para demostrar **persistencia real en PostgreSQL**.
5. *(Si el docente pide un cambio rápido de CRUD)*: Ten abierto `pedidos/serializers.py` y `pedidos/views.py` para ubicar rápido dónde agregar un campo/validación.

### Minuto 1:00 – 2:30 | Arquitectura y seguridad AWS
1. Muestra el **Índice de Evidencias** (`E01`–`E20`).
2. **API Gateway (`E10`, `E11`):** Muestra la URL de API Gateway, la configuración de *throttling* (`rate=2`, `burst=5`) y la salida de `scripts/probar_rate_limit.py` con respuestas `429 Too Many Requests`.
3. **RDS PostgreSQL (`E12`–`E14`):** Muestra la instancia separada de EC2, *Storage encryption: Enabled*, Security Group puerto `5432` restringido solo al SG de EC2 y `DB_SSLMODE=require`.
4. **S3 (`E15`, `E16`):** Muestra el bucket de estáticos con SSE-S3/SSE-KMS, *Block Public Access* y acceso controlado.

### Minuto 2:30 – 3:00 | SAST, DAST, CloudWatch y Respaldos
1. **SonarQube (`E07`) & OWASP ZAP (`E08`):** Muestra las capturas de ambos escaneos sobre tu proyecto y menciona el hallazgo principal analizado.
2. **CloudWatch (`E17`, `E18`):** Muestra la gráfica de `CPUUtilization` de tu EC2 y la alarma (+ SNS).
3. **Respaldos RDS (`E19`, `E20`):** Muestra respaldos automáticos/snapshot manual y señala la propuesta cada 7 h con EventBridge Scheduler + Lambda (`docs/lambda_respaldo_rds_7h.py`).

---

## Minuto 3:00 – 5:00 | Banco de Preguntas Orales (Bloques A, B, C, D)

> **Tip clave:** Siempre responde en dos partes: **(1) Definición conceptual exacta** y **(2) Cómo lo aplicaste exactamente en Dulce Arte**.

### Bloque A — Desarrollo Seguro: SAST y DAST (O1)
- **¿Qué diferencia hay entre SAST y DAST?**  
  - *Concepto:* SAST (*Static Application Security Testing*) analiza el código fuente en reposo (caja blanca) buscando bugs, secretos hardcodeados o malas prácticas sin ejecutar la app. DAST (*Dynamic Application Security Testing*) prueba la aplicación desplegada en ejecución (caja negra) enviando peticiones HTTP para detectar vulnerabilidades de runtime, cabeceras faltantes o fallos de configuración.  
  - *En Dulce Arte:* Usé **SonarQube** (`sonar-project.properties`) sobre las apps Django (`config`, `pedidos`, `productos`, `inventario`, `despachos`, `panel`) y **OWASP ZAP Baseline** contra la URL desplegada en AWS. Se complementan porque SonarQube revisa código/serializers y ZAP revisa cabeceras HTTP y respuestas reales de Nginx/Django.
- **¿Qué limitaciones tiene cada uno?**  
  SAST no detecta fallos de configuración en Nginx, puertos abiertos ni cabeceras HTTP de producción; DAST no ve código interno no expuesto ni fallos de lógica en módulos sin ruta pública.

### Bloque B — Criptografía y Contraseñas (O2)
- **Diferencia entre hash, cifrado y codificación:**  
  - *Hash:* Unidireccional e irreversible (verifica integridad/contraseñas).  
  - *Cifrado:* Reversible con una clave (protege confidencialidad, ej. RDS en reposo con KMS o TLS en tránsito).  
  - *Codificación:* Reversible sin clave (ej. Base64 en el payload de un JWT o UTF-8; **no cifra ni protege**).
- **¿Qué es MD5 y por qué no sirve para contraseñas?**  
  MD5 es un hash de 128 bits roto por colisiones y demasiado rápido en hardware moderno, lo que permite fuerza bruta masiva en segundos.
- **Diferencia entre SHA-1, SHA-2 y SHA-3:**  
  SHA-1 (160 bits) es inseguro por colisiones prácticas. SHA-2 (como SHA-256) es el estándar vigente usado dentro de `PBKDF2-SHA256`. SHA-3 (Keccak) usa construcción *sponge*, ofreciendo alternativa resistente a ataques de extensión de longitud.
- **¿Qué es un *salt* y cómo almacena Django las contraseñas?**  
  - *Concepto:* El *salt* es una cadena aleatoria única por usuario que se añade antes de hashear para neutralizar *rainbow tables* y evitar hashes idénticos para claves iguales.  
  - *En Dulce Arte:* En `config/settings.py` declaramos `PASSWORD_HASHERS` con `PBKDF2PasswordHasher` primero. Cada contraseña se guarda en `auth_user` como `pbkdf2_sha256$<iteraciones>$<salt>$<hash>`, nunca en texto plano (comprobado con `scripts/verificar_hash_jwt.py`).

### Bloque C — API Gateway, Throttling, DDoS y Seguridad de API (O3)
- **Diferencia entre autenticación, autorización, rate limiting y DDoS:**  
  - *Autenticación:* Quién eres (`POST /api/token/` emite JWT firmado).  
  - *Autorización:* Qué puedes hacer (`IsAdminUser` en `cambiar_estado` o `get_queryset` filtrando por `user.cliente`).  
  - *Rate limiting (throttling):* Cuántas peticiones por segundo aceptas (`rate=2 req/s`, `burst=5` en API Gateway devolviendo `429`).  
  - *Protección DDoS:* Mitigación de tráfico masivo distribuido que busca agotar red o cómputo.
- **HTTP API vs. REST API en API Gateway:**  
  HTTP API es más rápida y económica para proxy HTTP + JWT; REST API ofrece API Keys/Usage Plans, transformaciones VTL, caché e integración directa con AWS WAF.
- **¿Qué hacen AWS Shield y AWS WAF?**  
  - *AWS Shield:* Protección administrada contra ataques DDoS (capas 3/4 en Standard y capa 7 en Advanced).  
  - *AWS WAF:* Firewall de capa 7 que inspecciona peticiones HTTP(S) y bloquea patrones como SQLi, XSS o IPs maliciosas antes de llegar al backend.

### Bloque D — AWS: Cifrado, CloudWatch y Respaldos (O4)
- **¿Por qué RDS debe cifrarse al crear la instancia y cómo se protege el tráfico?**  
  El cifrado en reposo (KMS) de RDS no se activa con un simple botón después de creada la instancia; activarlo después exige crear un snapshot, copiarlo cifrado y restaurar una nueva instancia. En tránsito se protege con **TLS** (`DB_SSLMODE=require` en `config/settings.py`) y restringiendo el puerto `5432` en el Security Group solo a la EC2 backend.
- **En S3, diferencia entre cifrado, control de acceso y versionado:**  
  - *Cifrado (SSE-S3 / SSE-KMS):* Protege los datos en disco en reposo.  
  - *Control de acceso (IAM, Bucket Policy, Block Public Access, URLs prefirmadas):* Decide quién puede acceder y por cuánto tiempo.  
  - *Versionado:* Guarda historial de versiones del objeto para recuperarlo ante borrados o sobrescrituras accidentales.
- **En CloudWatch, diferencia entre métricas, logs y alarmas:**  
  - *Métricas:* Valores numéricos en el tiempo (`CPUUtilization` de nuestra EC2).  
  - *Logs:* Líneas de eventos/errores de sistema o aplicación.  
  - *Alarmas:* Condiciones sobre una métrica que disparan acciones (notificación por **Amazon SNS**).
- **Respaldo automático RDS vs. Snapshot manual y programación cada 7 horas:**  
  - *Automático:* Diario con retención y *Point-In-Time Recovery* (PITR al segundo); se borra al eliminar la instancia.  
  - *Snapshot manual:* Bajo demanda; persiste aunque borres la instancia hasta que lo elimines manualmente.  
  - *Cada 7 horas:* RDS nativamente solo programa ventana diaria (24 h). Para hacerlo cada 7 horas se usa **Amazon EventBridge Scheduler** (`rate(7 hours)`) disparando una **AWS Lambda** (`docs/lambda_respaldo_rds_7h.py`) que invoca `rds:CreateDBSnapshot` y notifica por **SNS**.
