# Índice y Checklist de Evidencias Numeradas — Evaluación N.º 4

> **Requisito de defensa (Pauta pág. 8):** En 5 minutos no se puede auditar todo desde cero; las evidencias deben estar **entregadas, numeradas y accesibles antes de la clase**.  
> Marca `[x]` a medida que agregues cada captura/archivo en tu carpeta de entrega o dentro de `docs/INFORME_TECNICO_EV4.md`.

---

## Índice Numerado de Evidencias

| ID | Criterio | Qué debe mostrar exactamente la evidencia (verificable) | Ubicación / Archivo | Estado |
|---|---|---|---|---|
| **E01** | P3 | Diagrama/arquitectura separada: EC2 Frontend, EC2 Backend, RDS PostgreSQL, S3, API Gateway, CloudWatch | Informe §1 / README | [ ] |
| **E02** | P1 / P2 | Demo funcional frontend (`index.html` / `/panel/`) creando o editando un pedido vía JSON (`fetch`) | Captura navegador + DevTools Network | [ ] |
| **E03** | P2 | Verificación en PostgreSQL (RDS) de que la operación del frontend persistió realmente en la tabla `pedidos_pedido` | Captura `psql` / DBeaver / Django shell | [ ] |
| **E04** | P1 / P4 | Obtención de JWT (`POST /api/token/`) con `access` y `refresh` y prueba CRUD (`GET/POST/PATCH/DELETE`) con `Bearer` | Captura Postman/curl + `tests_api_jwt.py` | [ ] |
| **E05** | P1 / P4 | Rechazo `401 Unauthorized` sin token y `403 Forbidden` de cliente intentando acción de admin (`cambiar_estado`) | Captura test / Postman | [ ] |
| **E06** | O2 / Act. 3 | Configuración `PASSWORD_HASHERS` en `config/settings.py` + salida de `scripts/verificar_hash_jwt.py` / tabla `auth_user` mostrando `pbkdf2_sha256$...` | `config/settings.py` + captura consola | [ ] |
| **E07** | P5 / Act. 2 | **SonarQube (SAST):** Captura del dashboard sobre el backend de Dulce Arte + detalle de al menos 1 hallazgo y su tratamiento | Captura SonarQube + Informe §3.2 | [ ] |
| **E08** | P5 / Act. 2 | **OWASP ZAP (DAST):** Captura de ejecución ZAP Baseline sobre tu URL desplegada + análisis de al menos 1 alerta / alcance | Captura reporte ZAP + Informe §3.3 | [ ] |
| **E09** | Sec. 8 | **Uso de IA:** 2+ recomendaciones de seguridad contrastadas con docs oficiales y justificación de aplicación o descarte | `prompts_ia.md` (Sección Ev. 4) | [x] |
| **E10** | P6 / Act. 4 | **API Gateway:** Captura de configuración del endpoint expuesto y regla de *throttling* (`rate=2`, `burst=5`) | Captura consola AWS API Gateway | [ ] |
| **E11** | P6 / Act. 4 | **Prueba Rate Limit:** Salida de `scripts/probar_rate_limit.py` mostrando respuestas `200` y rechazos `429 Too Many Requests` | Captura terminal | [ ] |
| **E12** | P3 / P7 | **RDS PostgreSQL:** Captura de instancia RDS separada de EC2 con **Storage encryption: Enabled** | Captura consola AWS RDS | [ ] |
| **E13** | P7 / Act. 5 | **RDS Security Group:** Regla inbound puerto `5432` restringido al SG de EC2 (no `0.0.0.0/0`) | Captura consola AWS EC2/RDS SG | [ ] |
| **E14** | P7 / Act. 5 | **Conexión Django ↔ RDS + TLS:** `.env.example` (`DB_SSLMODE=require`) y prueba de conectividad desde EC2 a RDS | Captura terminal EC2 / `settings.py` | [ ] |
| **E15** | P7 / Act. 6 | **Amazon S3:** Captura de propiedades del bucket con cifrado **SSE-S3 / SSE-KMS** y **Block Public Access** | Captura consola AWS S3 | [ ] |
| **E16** | P3 / P7 | **Amazon S3:** Captura de objeto/estático almacenado en S3, política IAM/Bucket Policy y carga funcional en la app | Captura consola S3 + navegador | [ ] |
| **E17** | P8 / Act. 7 | **CloudWatch Métricas:** Captura de gráfica de `CPUUtilization` (y otras métricas) de la instancia EC2 | Captura consola AWS CloudWatch | [ ] |
| **E18** | P8 / Act. 7 | **CloudWatch Alarma + SNS:** Captura de la alarma configurada y tópico/suscripción SNS | Captura consola AWS CloudWatch/SNS | [ ] |
| **E19** | P8 / Act. 8 | **Respaldos RDS:** Captura de configuración de respaldos automáticos (retención/ventana) y snapshot manual (o restricción) | Captura consola AWS RDS Backups | [ ] |
| **E20** | P8 / Act. 8 | **Diseño respaldo cada 7 horas:** Diagrama/explicación EventBridge Scheduler (`rate(7 hours)`) + Lambda `create_db_snapshot` | `docs/lambda_respaldo_rds_7h.py` + Informe §9 | [x] |

---

## Checklist Previo a la Sesión de Evaluación

- [ ] Repositorio actualizado en GitHub con `README.md`, `requirements.txt`, `config/`, apps, `docs/`, `scripts/`, `sonar-project.properties` y `prompts_ia.md`.
- [ ] **Verificado que NO haya archivos `.env`, contraseñas reales ni `.pem` subidos al repositorio público.**
- [ ] Tests locales pasando: `.\venv\Scripts\python.exe manage.py test panel pedidos` (17/17 OK).
- [ ] App desplegada en AWS respondiendo vía Frontend, EC2 Backend y API Gateway.
- [ ] Todas las capturas `E01`–`E20` insertadas en el informe o en una carpeta `evidencias/` ordenadas por número.
- [ ] Listo el guion de 5 minutos ([GUIA_DEFENSA_5MIN.md](GUIA_DEFENSA_5MIN.md)).
