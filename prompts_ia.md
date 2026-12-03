# 🤖 Uso de Inteligencia Artificial — Dulce Arte

**Proyecto 3 – Evaluación Backend INACAP 2026**

Este documento registra el uso de herramientas de Inteligencia Artificial durante el desarrollo del sistema Dulce Arte, conforme a las políticas académicas de INACAP sobre el uso ético de IA.

---

## 🧰 Herramientas Utilizadas

| Herramienta | Uso Principal |
|-------------|--------------|
| **Antigravity (Google DeepMind)** | Asistencia en desarrollo backend, generación de código Django, configuración de settings, creación de comandos de management |
| **ChatGPT (OpenAI)** | Consultas puntuales sobre sintaxis Django REST Framework y estructura de modelos |

---

## 📌 Prompts Utilizados

### 1. Estructura inicial del proyecto Django

**Prompt:**
> "Genera la estructura base de un proyecto Django 6.1 para una pastelería artesanal llamada Dulce Arte. Debe tener las apps: pedidos, productos, inventario, despachos y panel. Incluye configuración de PostgreSQL."

**Uso:** Punto de partida para la organización de apps y configuración base del proyecto.

---

### 2. Modelos de datos

**Prompt:**
> "Diseña los modelos Django para un sistema de pastelería: Cliente (con FK a User), Pedido (con estados: recibido, preparacion, horneado, calidad, listo, entregado), Ingrediente (con stock_actual y stock_minimo), Despacho (con FK a Pedido y campos de dirección, ruta, estado) y MovimientoInventario. Usa DecimalField para precios y stocks."

**Uso:** Base para los modelos en cada app. Se adaptaron los campos según las necesidades específicas del proyecto.

---

### 3. Vistas del panel de administración

**Prompt:**
> "Crea vistas Django con login_required para un dashboard de pastelería que muestre: total de pedidos activos, ingredientes bajo stock mínimo, despachos pendientes, y últimos 5 pedidos. Usa Class-Based Views donde sea apropiado."

**Uso:** Estructura de las vistas en `panel/views.py`. Se modificó para adaptar al diseño visual del proyecto.

---

### 4. API REST con Django REST Framework

**Prompt:**
> "Genera ViewSets con DRF para los modelos Pedido, Cliente, Ingrediente y Despacho. Incluye serializers con validaciones básicas (precio_total > 0, fecha_entrega futura) y configura el router en urls.py."

**Uso:** Base para los serializers y viewsets de la API REST. Se agregaron validaciones adicionales y permisos personalizados.

---

### 5. Comando seed_demo

**Prompt:**
> "Crea un comando Django de management llamado seed_demo que use update_or_create para crear usuarios demo (admin y camilasoto), un cliente vinculado al usuario camilasoto, 10 ingredientes con stock, 4 clientes extra, 5 pedidos en distintos estados, y 2 despachos. Todo dentro de una transaction.atomic()."

**Uso:** Comando completo para poblar la base de datos con datos de demostración reproducibles.

---

### 6. Configuración de settings.py para producción

**Prompt:**
> "Mejora este settings.py de Django para usar python-dotenv con variables de entorno para SECRET_KEY, DEBUG, ALLOWED_HOSTS y credenciales de PostgreSQL. Agrega STATIC_ROOT para collectstatic. Mantén SQLite para tests."

**Uso:** Refactorización del `config/settings.py` para soportar entornos de desarrollo y producción.

---

### 7. Guía de despliegue en AWS EC2

**Prompt:**
> "Escribe una guía paso a paso para desplegar una aplicación Django en AWS EC2 con Ubuntu 24.04, usando Gunicorn como servidor WSGI, Nginx como proxy inverso, PostgreSQL como base de datos y systemd para gestionar el servicio."

**Uso:** Base para la sección de despliegue en AWS en el README.md.

---

### 8. Tests unitarios

**Prompt:**
> "Genera tests Django para la app panel que verifiquen: (1) acceso sin autenticación redirige a login, (2) usuario autenticado accede al dashboard, (3) el modelo Cliente se crea correctamente, (4) el modelo Pedido tiene el estado por defecto correcto."

**Uso:** Estructura base de los tests. Se ampliaron con casos específicos del proyecto.

---

## ⚖️ Consideraciones Éticas

1. **Revisión humana**: Todo el código generado por IA fue revisado, comprendido y adaptado. No se utilizó código sin entender su funcionamiento.

2. **Aprendizaje activo**: Las herramientas de IA se usaron como apoyo pedagógico, no como sustituto del aprendizaje. Cada prompt fue precedido por investigación propia.

3. **Transparencia**: Este documento declara de forma honesta y completa el uso de IA en el proyecto, conforme a las políticas académicas de INACAP.

4. **Originalidad**: La arquitectura del sistema, las decisiones de diseño, la adaptación de los modelos al dominio de negocio y la integración entre componentes fueron decisiones tomadas por el estudiante.

5. **Responsabilidad**: El código final, incluyendo su corrección, seguridad y funcionamiento, es responsabilidad del desarrollador del proyecto.

---

## 📊 Estimación de Contribución

| Componente | Desarrollo Propio | Asistido por IA |
|------------|:-----------------:|:---------------:|
| Modelos de datos | 60% | 40% |
| Vistas y lógica de negocio | 70% | 30% |
| Templates HTML/CSS | 85% | 15% |
| API REST (serializers/viewsets) | 55% | 45% |
| Configuración y despliegue | 50% | 50% |
| Tests unitarios | 65% | 35% |
| Documentación | 70% | 30% |

---

*Documento elaborado con honestidad académica para el Proyecto 3 — INACAP 2026.*

---

## 🔐 Evaluación N.º 4 — Recomendaciones de Seguridad con IA, Contraste Oficial y Decisiones

Para cumplir con la **Sección 8** de la pauta, se documentan recomendaciones concretas de seguridad obtenidas mediante herramientas de IA, contrastadas directamente con documentación oficial y justificadas en su aplicación o descarte dentro de **Dulce Arte**.

### Recomendación 1: Autenticación Stateless con JWT y expiración acotada de tokens
- **Recomendación obtenida de la IA:**  
  Reemplazar `SessionAuthentication` por `JWTAuthentication` usando `djangorestframework-simplejwt`, configurar `ACCESS_TOKEN_LIFETIME` corto (60 min) y `REFRESH_TOKEN_LIFETIME` (1 día), exigir el esquema `Bearer` y mantener `IsAuthenticated` como permiso global por defecto.
- **Contraste con documentación oficial:**  
  - *Django REST Framework – Authentication* y *Simple JWT Settings*: confirman que `JWTAuthentication` valida el encabezado `Authorization: Bearer <token>` firmado criptográficamente y que `DEFAULT_AUTHENTICATION_CLASSES` admite una lista ordenada de clases (permitiendo coexistir `JWTAuthentication` y `SessionAuthentication`).
  - *OWASP API Security Top 10 (API2:2023 Broken Authentication)*: recomienda tokens firmados con vida útil acotada y rechazar peticiones sin credenciales válidas (`401 Unauthorized`).
- **Decisión (Aplicada parcialmente / Adaptada):**  
  **Aplicada con convivencia controlada:** Se integró `JWTAuthentication` en `config/settings.py` y se expusieron `/api/token/`, `/api/token/refresh/` y `/api/token/verify/` en `config/urls.py`. **Se descartó eliminar `SessionAuthentication`** para no romper la navegación web renderizada por Django (`/panel/`, formularios CSRF y cookies de sesión existentes), logrando compatibilidad dual entre web tradicional y clientes REST/API Gateway.

---

### Recomendación 2: Hashing de contraseñas con Argon2 vs. PBKDF2-SHA256 y TLS obligatorio hacia RDS
- **Recomendación obtenida de la IA:**  
  1) Cambiar el hasher primario de contraseñas a `Argon2PasswordHasher` instalando `argon2-cffi`.  
  2) Activar `sslmode='require'` de forma fija en `DATABASES['default']['OPTIONS']` para cifrar el tráfico hacia PostgreSQL.
- **Contraste con documentación oficial:**  
  - *Django Official Docs – Password Management (`PASSWORD_HASHERS`)*: indica que Argon2 es el algoritmo ganador de la Password Hashing Competition, pero también establece que `PBKDF2PasswordHasher` (PBKDF2 con SHA-256, salt aleatorio de 128 bits e iteraciones recomendadas por NIST) es seguro por defecto, no requiere librerías C externas y mantiene compatibilidad con contraseñas existentes sin obligar a migración inmediata ni fallar si falta `argon2-cffi`.
  - *AWS RDS Documentation – Using SSL/TLS to encrypt a connection to a DB instance* y *psycopg3 Docs*: confirman que `sslmode='require'` cifra el canal en tránsito entre EC2 y RDS PostgreSQL, pero fallaría en instancias PostgreSQL locales de desarrollo que no tengan TLS configurado.
- **Decisión (Una descartada/pospuesta y una aplicada de forma condicional):**  
  - **Hasher Argon2 (Descartada como primario en esta entrega):** Se mantuvo `PBKDF2PasswordHasher` explícitamente en primer lugar de `PASSWORD_HASHERS` (junto con `ScryptPasswordHasher` como respaldo) para preservar el 100% de compatibilidad con los usuarios ya persistidos en RDS y evitar dependencias compiladas adicionales en EC2, cumpliendo igualmente con almacenamiento seguro con *salt*.
  - **TLS hacia RDS (`DB_SSLMODE`, Aplicada):** Se implementó `OPTIONS={'sslmode': DB_SSLMODE}` leído desde variable de entorno (`.env.example` define `DB_SSLMODE=require` para RDS), de modo que en producción con RDS cifra el tráfico en tránsito y en desarrollo local sigue funcionando sin errores.

---

### Recomendación 3: Protección de API con Rate Limiting y Validación de Entrada en Serializers
- **Recomendación obtenida de la IA:**  
  No confiar solo en la seguridad perimetral de API Gateway (throttling), sino agregar validaciones explícitas (`validate_*`) en los `ModelSerializer` de DRF para rechazar precios negativos, stocks negativos o cantidades `<= 0` con HTTP `400 Bad Request`.
- **Contraste con documentación oficial:**  
  - *DRF Official Docs – Serializers Validation*: valida los datos de entrada antes de `serializer.save()` y retorna automáticamente `400 Bad Request`.
  - *AWS API Gateway Docs – Throttle requests to your REST/HTTP APIs*: explica que el throttling de API Gateway protege disponibilidad mediante *token bucket*, pero no sustituye la validación de reglas de negocio en el backend.
- **Decisión (Aplicada):**  
  **Aplicada** en `pedidos/serializers.py`, `productos/serializers.py`, `inventario/serializers.py` y `despachos/serializers.py`, verificada mediante pruebas automáticas en `pedidos/tests_api_jwt.py`.

