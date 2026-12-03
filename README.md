# Dulce Arte — API RESTful, Seguridad y Arquitectura AWS

**Evaluación N.º 4 – Programación Backend (INACAP 2026)**  
Sistema web y API RESTful para la gestión de pedidos personalizados, inventario de insumos, cotizaciones y despachos climatizados de una pastelería artesanal, desplegado con **Django + Django REST Framework + PostgreSQL (Amazon RDS) + S3 + Amazon API Gateway + CloudWatch**.

---

## Arquitectura del Sistema

```text
Cliente / Navegador
   ├──► EC2 Frontend / Interfaz Web (HTML + Tailwind + fetch JSON + JWT)
   │        └──► S3 Bucket (estáticos / recursos con SSE-S3/KMS y acceso controlado)
   └──► Amazon API Gateway (Throttling: 2 req/s, ráfaga 5)
            └──► EC2 Backend (Nginx + Gunicorn + Django REST Framework + SimpleJWT)
                     └──► Amazon RDS PostgreSQL (SG puerto 5432, cifrado en reposo, TLS, respaldos)

Observabilidad y Seguridad externa:
   • Amazon CloudWatch (métricas EC2, alarmas y notificación SNS)
   • SonarQube (SAST sobre código backend)
   • OWASP ZAP Baseline (DAST sobre aplicación desplegada)
```

---

## Stack Tecnológico

| Componente | Tecnología |
|---|---|
| Backend & API REST | Django 6.1 + Django REST Framework 3.18 |
| Autenticación API | JWT (`djangorestframework-simplejwt`) + Sesiones Django |
| Hashing de contraseñas | `PBKDF2PasswordHasher` (SHA-256 + salt aleatorio) |
| Base de Datos | PostgreSQL en Amazon RDS (aislada de EC2) |
| Almacenamiento Estáticos | Amazon S3 (SSE-S3 / SSE-KMS + Block Public Access) |
| Puerta de Enlace API | Amazon API Gateway (Rate Limiting / Throttling) |
| Monitoreo | Amazon CloudWatch (+ Amazon SNS) |
| Seguridad SAST / DAST | SonarQube + OWASP ZAP |

---

## Entidades Relacionadas y Endpoints CRUD

El backend implementa **7 entidades relacionadas** (`Cliente`, `Pedido`, `DetallePedido`, `Cotizacion`, `Ingrediente`, `Despacho`, `MovimientoInventario`) con operaciones CRUD completas (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`), validaciones en serializers y códigos HTTP apropiados (`200`, `201`, `204`, `400`, `401`, `403`, `404`).

### Autenticación JWT
| Método | Endpoint | Descripción |
|---|---|---|
| `POST` | `/api/token/` | Obtener par de tokens (`access` y `refresh`) |
| `POST` | `/api/token/refresh/` | Renovar token `access` |
| `POST` | `/api/token/verify/` | Verificar validez de un token |
| `POST` | `/login/` | Inicio de sesión web (sesión + JWT en frontend) |
| `POST` | `/registro/` | Registro de usuario y creación de `Cliente` |

### Recursos API REST (`/api/`)
| Recurso | Métodos | Permisos |
|---|---|---|
| `/api/pedidos/` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE` | Autenticado (filtrado por cliente o staff) |
| `/api/pedidos/{id}/cambiar_estado/` | `PATCH`, `POST` | Solo Staff (`IsAdminUser`) |
| `/api/pedidos/rastreo/?codigo=...` | `GET` | Público (`AllowAny`) |
| `/api/clientes/` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE` | Staff crea/elimina; cliente ve su perfil |
| `/api/detalles-pedidos/` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE` | Lectura autenticado; escritura Staff |
| `/api/cotizaciones/` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE` | Autenticado (vinculado a su `Cliente`) |
| `/api/ingredientes/` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE` | Lectura pública; escritura Staff |
| `/api/ingredientes/{id}/reabastecer/` | `POST` | Solo Staff (`IsAdminUser`) |
| `/api/despachos/` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE` | Lectura cliente propio / Staff; escritura Staff |
| `/api/despachos/{id}/firmar_entrega/` | `POST` | Solo Staff (`IsAdminUser`) |
| `/api/movimientos-inventario/` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE` | Solo Staff (`IsAdminUser`) |

---

## Configuración Local

```bash
# 1. Crear y activar entorno virtual
python -m venv venv
.\venv\Scripts\activate      # Windows
# source venv/bin/activate   # Linux/macOS

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Configurar variables de entorno (no subir .env)
cp .env.example .env

# 4. Migraciones y datos de prueba
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py seed_demo

# 5. Ejecutar servidor local
.\venv\Scripts\python.exe manage.py runserver
```

---

## Pruebas Automatizadas y Scripts de Verificación

```bash
# Suite completa de tests (sesión, CRUD, JWT, permisos, validaciones y hash PBKDF2)
.\venv\Scripts\python.exe manage.py test panel pedidos

# Evidencia de hashing seguro (PBKDF2 + salt) y prueba JWT en vivo
.\venv\Scripts\python.exe scripts/verificar_hash_jwt.py
.\venv\Scripts\python.exe scripts/verificar_hash_jwt.py --url http://127.0.0.1:8000 --username admin --password TU_CLAVE

# Prueba de Rate Limiting en Amazon API Gateway
.\venv\Scripts\python.exe scripts/probar_rate_limit.py --url https://TU_API_ID.execute-api.us-east-1.amazonaws.com/prod/api/ingredientes/ --total 15
```

---

## Documentación y Entregables (Evaluación N.º 4)

- [Informe Técnico (Borrador Completo)](docs/INFORME_TECNICO_EV4.md)
- [Índice y Checklist de Evidencias Numeradas](docs/INDICE_EVIDENCIAS.md)
- [Guía Rápida de Defensa Oral y Práctica (5 minutos)](docs/GUIA_DEFENSA_5MIN.md)
- [Uso de Inteligencia Artificial y Validación de Seguridad](prompts_ia.md)
- [Ejemplo Lambda de Respaldo RDS cada 7 horas](docs/lambda_respaldo_rds_7h.py)
- [Configuración SAST SonarQube](sonar-project.properties)
