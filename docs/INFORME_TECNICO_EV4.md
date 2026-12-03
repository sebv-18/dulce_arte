# Informe Técnico — Evaluación N.º 4: Programación Backend

**Proyecto:** Dulce Arte (Sistema de Gestión de Pastelería Artesanal)  
**Asignatura:** Programación Backend — Unidad 3: API RESTful, Arquitectura AWS, Integración y Seguridad  
**Estudiante:** *[Completar nombre completo]*  
**Fecha:** *[Completar fecha de entrega]*

---

## 1. Arquitectura Obligatoria Implementada

El sistema **Dulce Arte** separa procesamiento, persistencia, almacenamiento de estáticos, exposición de API y observabilidad siguiendo la arquitectura exigida:

| Componente Obligatorio | Implementación en Dulce Arte | Evidencia |
|---|---|---|
| **EC2 Frontend** | Interfaz web (`index.html`, `panel/templates/panel/inicio.html`) servida por Nginx/EC2 y comunicada vía `fetch` JSON + JWT | `E01`, `E03` |
| **EC2 Backend** | Django 6.1 + Django REST Framework 3.18 ejecutándose con Gunicorn detrás de Nginx | `E01`, `E02` |
| **RDS PostgreSQL** | Instancia PostgreSQL administrada separada de EC2, puerto `5432` restringido por Security Group, cifrado en reposo y TLS | `E12`–`E14` |
| **Amazon S3** | Bucket para recursos estáticos/archivos con SSE-S3/SSE-KMS, Block Public Access y acceso controlado | `E15`, `E16` |
| **Amazon API Gateway** | Exposición de endpoints del backend con *rate limiting* / *throttling* configurado (`rate=2 req/s`, `burst=5`) | `E10`, `E11` |
| **Amazon CloudWatch** | Métricas de EC2 (`CPUUtilization`, red, estado), alarma configurada y notificación Amazon SNS | `E17`, `E18` |
| **SonarQube (SAST)** | Análisis estático sobre `config/`, `pedidos/`, `productos/`, `inventario/`, `despachos/`, `panel/` | `E07` |
| **OWASP ZAP (DAST)** | Análisis dinámico (ZAP Baseline / exploración pasiva) sobre la URL desplegada | `E08` |
| **JWT** | `djangorestframework-simplejwt` (`/api/token/`, `/api/token/refresh/`, `/api/token/verify/`) | `E04`, `E05` |

> **[INSERTAR CAPTURA E01]:** Diagrama o esquema de la arquitectura AWS desplegada (EC2, API Gateway, RDS, S3, CloudWatch).

---

## 2. Actividad 1 — Desarrollo e Integración de la API RESTful (P1, P2, P4)

### 2.1 Entidades Relacionadas (7 modelos en PostgreSQL)
1. `Cliente` (`pedidos/models.py`): relación `OneToOneField` con `django.contrib.auth.models.User`.
2. `Pedido` (`pedidos/models.py`): relación `ForeignKey` con `Cliente` (`on_delete=models.PROTECT`).
3. `DetallePedido` (`pedidos/models.py`): relación `ForeignKey` con `Pedido` y `Ingrediente`.
4. `Cotizacion` (`pedidos/models.py`): relación `ForeignKey` con `Cliente`.
5. `Ingrediente` (`productos/models.py`): insumos y control de stock mínimo.
6. `Despacho` (`despachos/models.py`): relación `OneToOneField` con `Pedido`.
7. `MovimientoInventario` (`inventario/models.py`): trazabilidad `ForeignKey` con `Ingrediente` y `Pedido`.

### 2.2 Endpoints CRUD, Serializers, Validaciones y Códigos HTTP
Todos los ViewSets heredan de `rest_framework.viewsets.ModelViewSet`, exponiendo `GET` (list/retrieve), `POST`, `PUT`, `PATCH` y `DELETE` bajo `/api/`:
- `/api/pedidos/` (+ `@action` `cambiar_estado` y `rastreo`)
- `/api/clientes/`
- `/api/detalles-pedidos/`
- `/api/cotizaciones/`
- `/api/ingredientes/` (+ `@action` `reabastecer`)
- `/api/despachos/` (+ `@action` `firmar_entrega`)
- `/api/movimientos-inventario/`

**Validaciones implementadas en serializers:**
- `PedidoSerializer`: `precio_total > 0`, `descripcion` no vacía (`400 Bad Request` si falla).
- `DetallePedidoSerializer`: `cantidad > 0`.
- `CotizacionSerializer`: `precio_estimado > 0`, `descripcion` obligatoria.
- `ClienteSerializer`: `nombre >= 2` caracteres, `telefono >= 7` caracteres.
- `IngredienteSerializer`: `stock_actual >= 0`, `stock_minimo >= 0`.
- `MovimientoInventarioSerializer`: `cantidad > 0`, `motivo` obligatorio.
- `DespachoSerializer`: `direccion >= 5` caracteres.

### 2.3 Autenticación JWT y Autorización
En `config/settings.py`:
- `JWTAuthentication` (primaria para clientes API con cabecera `Authorization: Bearer <token>`) junto con `SessionAuthentication` (para compatibilidad web).
- Permiso global `IsAuthenticated`, más reglas granulares por recurso:
  - Endpoints sin token retornan `401 Unauthorized`.
  - Clientes autenticados solo consultan/crean sus propios pedidos y cotizaciones; reciben `403 Forbidden` en acciones de taller (`cambiar_estado`, `reabastecer`, `firmar_entrega`, `movimientos-inventario`).
  - Usuarios `is_staff` (`IsAdminUser`) gestionan taller, inventario y despachos.

### 2.4 Integración Frontend ↔ Backend vía JSON/fetch
En `index.html` y `panel/templates/panel/inicio.html`:
- El helper `apiFetch()` adjunta automáticamente `Authorization: Bearer <access>` (obtenido desde `/api/token/` al iniciar sesión) y renueva con `/api/token/refresh/` si recibe `401`.
- Operaciones integradas contra PostgreSQL en RDS:
  - Cotizador personalizado y carrito (`checkoutCartToKitchen`) → `POST /api/pedidos/` (`201 Created`).
  - Rastreador en vivo (`searchOrderTracking`) → `GET /api/pedidos/rastreo/?codigo=...` (`200 OK`).
  - Tablero Kanban (`moveOrderStep` / drag & drop) → `POST /api/pedidos/{id}/cambiar_estado/`.
  - Reabastecimiento → `POST /api/ingredientes/{id}/reabastecer/`.
  - Firma de entrega → `POST /api/despachos/{id}/firmar_entrega/`.

> **[INSERTAR CAPTURAS E02–E05]:** Operación desde el frontend, JSON en Network/Postman con JWT y verificación del registro persistido en PostgreSQL RDS.

---

## 3. Actividad 2 — Desarrollo Seguro: SAST y DAST (P5, O1)

### 3.1 Comparación SAST vs. DAST

| Criterio | SAST (SonarQube) | DAST (OWASP ZAP) |
|---|---|---|
| **Momento de ejecución** | Sobre código fuente en reposo (sin ejecutar la app) | Sobre la aplicación desplegada y en ejecución |
| **Visibilidad** | Caja blanca (analiza código, imports, flujos, configuración) | Caja negra (analiza respuestas HTTP, cabeceras, endpoints) |
| **Qué detecta** | Credenciales hardcodeadas, SQLi en código, *code smells*, bugs, duplicación, funciones inseguras | Cabeceras faltantes (`CSP`, `X-Content-Type-Options`, `HSTS`), cookies sin `HttpOnly`/`Secure`, exposición de errores, XSS reflejado |
| **Limitaciones** | No detecta errores de infraestructura/Nginx/AWS ni fallos de runtime o configuración de red | No ve código muerto ni lógica interna no expuesta; limitado por rutas/autenticación configurada |

### 3.2 Ejecución de SonarQube (SAST)
- **Archivo de configuración:** `sonar-project.properties` (`sonar.sources=config,pedidos,productos,inventario,despachos,panel`).
- **Comando ejecutado:**
  ```bash
  sonar-scanner
  ```
- **Alcance y hallazgos:** *[Completar con los hallazgos reales obtenidos al correr SonarQube sobre este repositorio, p. ej. `SECRET_KEY` fallback o code smells en vistas/templates, y cómo se corrigió o justificó].*

> **[INSERTAR CAPTURA E07]:** Dashboard de SonarQube con Quality Gate, métricas y detalle de al menos 1 hallazgo analizado.

### 3.3 Ejecución de OWASP ZAP Baseline (DAST)
- **Comando ejecutado sobre la aplicación desplegada:**
  ```bash
  docker run -t ghcr.io/zaproxy/zaproxy:stable zap-baseline.py -t http://<TU-IP-O-URL-DESPLEGADA> -r zap_report.html
  ```
- **Alcance y alertas:** *[Completar con el resumen de alertas `High/Medium/Low/Informational`, p. ej. ausencia de cabeceras `Content-Security-Policy` o `Strict-Transport-Security` en HTTP sin TLS, y su análisis/mitigación].*

> **[INSERTAR CAPTURA E08]:** Reporte HTML/consola de OWASP ZAP Baseline con al menos 1 alerta analizada.

---

## 4. Actividad 3 — Protección de Contraseñas y Criptografía (P4, O2)

### 4.1 Marco Conceptual
- **Función hash y propiedades:** Transforma una entrada de longitud arbitraria en un resumen de longitud fija. Propiedades: determinista, rápida de calcular, **unidireccional** (resistente a preimagen), **efecto avalancha** y resistente a colisiones.
- **Hash vs. Cifrado vs. Codificación:**
  - *Hash:* Irreversible (sin clave de descifrado), usado para integridad y verificación de contraseñas.
  - *Cifrado:* Reversible mediante una clave secreta (simétrico AES o asimétrico RSA), usado para confidencialidad.
  - *Codificación:* Transformación reversible sin secreto (Base64, UTF-8), usada para transporte/formato, **no brinda seguridad**.
- **MD5:** Algoritmo de 128 bits obsoleto y criptográficamente roto (colisiones rápidas y extremadamente veloz en GPU), inadecuado para contraseñas.
- **SHA-1 vs. SHA-2 vs. SHA-3:**
  - *SHA-1 (160 bits):* Vulnerable a colisiones prácticas; obsoleto para seguridad.
  - *SHA-2 (SHA-256 / SHA-512):* Familia segura vigente (usada dentro de PBKDF2-HMAC-SHA256).
  - *SHA-3 (Keccak):* Estándar moderno con estructura interna diferente (*sponge construction*), resistente a ataques de extensión de longitud.
- **Salt:** Valor aleatorio único generado por usuario (`os.urandom` / `get_random_string`) que se concatena a la contraseña antes de hashear. Impide ataques con *rainbow tables* y evita que dos usuarios con igual clave tengan el mismo hash.
- **Almacenamiento en Django (PBKDF2 / Argon2):** Django utiliza funciones de derivación de clave lentas con factor de costo configurable. En `config/settings.py` se configura `PBKDF2PasswordHasher` (formato `pbkdf2_sha256$<iteraciones>$<salt>$<hash>`) y `ScryptPasswordHasher`; `Argon2PasswordHasher` agrega resistencia adicional a memoria GPU mediante `argon2-cffi`.

### 4.2 Evidencia Práctica en Dulce Arte
Comando ejecutado (`scripts/verificar_hash_jwt.py`):
```bash
.\venv\Scripts\python.exe scripts/verificar_hash_jwt.py
```
Demuestra que ninguna contraseña se guarda en texto plano, que dos hashes de la misma clave difieren por el *salt* y que `check_password()` valida correctamente.

> **[INSERTAR CAPTURA E06]:** Salida de `scripts/verificar_hash_jwt.py` y/o consulta en `auth_user` mostrando `pbkdf2_sha256$...`.

---

## 5. Actividad 4 — Amazon API Gateway y Protección de la API (P6, O3)

### 5.1 HTTP API vs. REST API (Justificación)
Amazon API Gateway ofrece principalmente **HTTP API** y **REST API**:
- **HTTP API:** Menor latencia y costo (~70% más económica), ideal para proxy directo HTTP hacia EC2 con soporte nativo de throttling por ruta/etapa y JWT authorizers.
- **REST API:** Mayor conjunto de capacidades (API Keys + Usage Plans por cliente, transformación VTL de payloads, validación de esquemas, caché de respuestas e integración directa con AWS WAF).
- **Elección en este proyecto:** *[Indicar cuál creaste en AWS: HTTP API o REST API]*, configurada con integración HTTP proxy hacia el backend Django en EC2 y exponiendo `/api/{proxy+}` (incluyendo `/api/token/`, `/api/pedidos/`, `/api/ingredientes/`).

### 5.2 Configuración de Rate Limiting y Verificación
- En la etapa (`$default` o `prod`) se configuró un límite de prueba reducido: **tasa de 2 solicitudes/segundo** y **ráfaga (*burst*) de 5 solicitudes**.
- Se ejecutó `scripts/probar_rate_limit.py` enviando 15 solicitudes seguidas, observando respuestas `200 OK` iniciales seguidas de rechazos `429 Too Many Requests` al agotarse el *token bucket*.

> **[INSERTAR CAPTURAS E10 y E11]:** Configuración de throttling en consola de API Gateway + salida de `scripts/probar_rate_limit.py` mostrando HTTP 429.

### 5.3 Diferencia entre Autenticación, Autorización, Rate Limiting, DDoS, Shield y WAF
- **Autenticación:** Verifica *quién* eres (JWT en `/api/token/`, sesiones).
- **Autorización:** Verifica *qué puedes hacer* (`IsAdminUser`, filtrado de pedidos por `cliente`).
- **Rate Limiting / Throttling:** Limita la *frecuencia de solicitudes* para proteger disponibilidad y evitar abuso (HTTP `429`).
- **Protección DDoS:** Mitiga ataques distribuidos masivos orientados a saturar red/recursos.
- **AWS Shield:** Servicio administrado contra ataques DDoS en capas 3/4 (Standard activo por defecto en AWS) y capa 7 con mitigación avanzada (Shield Advanced).
- **AWS WAF:** Firewall de aplicaciones web (capa 7 HTTP/HTTPS) que filtra patrones maliciosos (SQLi, XSS, IPs bloqueadas, reglas por tasa) antes de llegar a API Gateway/ALB.

---

## 6. Actividad 5 — Seguridad de PostgreSQL en Amazon RDS (P3, P7)

- **Separación de EC2:** La base de datos corre en una instancia **Amazon RDS PostgreSQL** independiente de la instancia EC2 del backend (no en `localhost`).
- **Conectividad y credenciales:** Django se conecta vía variables de entorno (`DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_PORT`, `DB_SSLMODE=require` en `.env`, sin exponer credenciales reales en Git).
- **Security Group:** Regla de entrada en el SG de RDS restringiendo el puerto **TCP `5432`** únicamente al **Security Group de la EC2 backend** (nunca `0.0.0.0/0`).
- **Cifrado en reposo:** Activado al momento de crear la instancia RDS mediante AWS KMS (*Encryption enabled*). *Nota técnica:* No puede activarse con un interruptor posterior sobre una instancia creada sin cifrado; requeriría crear un snapshot, copiarlo con cifrado habilitado y restaurar una nueva instancia.
- **Cifrado en tránsito (TLS):** Configurado en Django mediante `DB_SSLMODE=require` en `DATABASES['default']['OPTIONS']` para exigir conexión TLS hacia RDS.

> **[INSERTAR CAPTURAS E12–E14]:** Resumen de instancia RDS (Storage encryption: Enabled), Security Group (puerto 5432 restringido) y conexión verificada desde Django.

---

## 7. Actividad 6 — Seguridad del Bucket Amazon S3 (P3, P7, O4)

- **Bucket dedicado:** Almacena archivos estáticos y recursos de Dulce Arte separado del cómputo EC2.
- **Cifrado en reposo:** Configurado con **SSE-S3** (claves administradas por S3) o **SSE-KMS** (claves administradas en AWS KMS con auditoría en CloudTrail).
- **Block Public Access y Control de Acceso:** Política de *Block Public Access* activa para evitar exposición accidental de todo el bucket; acceso controlado mediante roles **IAM**, políticas de bucket restrictivas o **URLs prefirmadas** (*presigned URLs*) con expiración temporal para recursos privados.
- **Diferencia clave:**
  - *Cifrado:* Protege la confidencialidad de los bytes almacenados en disco (SSE-S3 / SSE-KMS).
  - *Control de acceso:* Define *quién* puede leer/escribir objetos (IAM, Bucket Policy, Block Public Access, Presigned URLs).
  - *Versionado:* Conserva múltiples versiones de un objeto frente a sobrescrituras o eliminaciones accidentales (disponibilidad/recuperación, no confidencialidad).

> **[INSERTAR CAPTURAS E15 y E16]:** Propiedades del bucket S3 (cifrado + Block Public Access) y permisos/objeto almacenado accesible desde la aplicación.

---

## 8. Actividad 7 — Monitoreo con Amazon CloudWatch (P8, O4)

- **Métricas EC2 consultadas:** `CPUUtilization`, `NetworkIn`, `NetworkOut`, `StatusCheckFailed`.
- **Alarma configurada:** Alarma sobre `CPUUtilization` (p. ej. umbral `> 70%` durante 2 períodos de evaluación) en estado `OK` / `Insufficient data` / `In alarm`.
- **Notificación:** Integración con **Amazon SNS** (tópico y suscripción por correo electrónico).
- **Diferencia entre Métricas, Logs y Alarmas:**
  - *Métricas:* Series de datos numéricos en el tiempo (ej. `% CPU`, latencia).
  - *Logs:* Registros detallados de eventos o trazas de aplicación/sistema (ej. errores Gunicorn/Nginx/Django).
  - *Alarmas:* Reglas que evalúan una métrica contra un umbral en un intervalo y disparan acciones (ej. enviar notificación SNS).

> **[INSERTAR CAPTURAS E17 y E18]:** Gráfica de métricas EC2 en CloudWatch y detalle de alarma configurada (+ SNS).

---

## 9. Actividad 8 — Respaldos y Recuperación RDS (P8, O4)

- **Respaldos automáticos RDS:** Habilitados con ventana de respaldo diaria y período de retención configurado (permite *Point-In-Time Recovery* dentro de la ventana de retención).
- **Snapshot manual:** Generado bajo demanda en consola RDS (o justificación si AWS Academy restringe alguna opción).
- **Diferencia entre respaldo automático y snapshot manual:**
  - *Respaldo automático:* Administrado por RDS diariamente + logs de transacciones; permite restauración puntual al segundo (PITR) y se elimina al borrar la instancia (según retención).
  - *Snapshot manual:* Disparado por el usuario/automatización; permanece hasta que se elimina explícitamente, incluso si se borra la instancia RDS.
- **Alternativas de recuperación:**
  1. Restauración a un punto en el tiempo (*Point-In-Time Recovery / PITR*) creando una nueva instancia RDS.
  2. Restauración desde un snapshot automático o manual hacia una nueva instancia RDS.
- **Diseño de respaldo cada 7 horas (EventBridge Scheduler + Lambda):**
  - Amazon RDS solo permite programar respaldos automáticos nativos en ventana diaria (cada 24 h), no cada 7 horas.
  - Solución propuesta (código implementado en `docs/lambda_respaldo_rds_7h.py`):
    1. **Amazon EventBridge Scheduler** con expresión `rate(7 hours)`.
    2. Invoca una función **AWS Lambda** con rol IAM (`rds:CreateDBSnapshot`, `rds:AddTagsToResource`, `sns:Publish`).
    3. Lambda llama a `rds.create_db_snapshot(...)` con identificador único por timestamp y notifica por **Amazon SNS**.

> **[INSERTAR CAPTURAS E19 y E20]:** Configuración de respaldos automáticos de RDS y snapshot manual creado.

---

## 10. Uso de Inteligencia Artificial (Sección 8)

Ver detalle completo con las **3 recomendaciones de seguridad**, contraste con documentación oficial (Django, DRF SimpleJWT, OWASP, AWS Docs) y justificación técnica en [prompts_ia.md](../prompts_ia.md).
