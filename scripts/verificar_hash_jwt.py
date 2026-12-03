r"""
Evidencia práctica de Hashing Seguro de Contraseñas (Actividad 3) y Flujo JWT (Actividad 1).

Uso local (sin modificar usuarios existentes):
    .\venv\Scripts\python.exe scripts/verificar_hash_jwt.py

Opcional: probar contra un servidor en ejecución (local o AWS API Gateway):
    .\venv\Scripts\python.exe scripts/verificar_hash_jwt.py --url http://127.0.0.1:8000 --username admin --password TU_CLAVE
"""
import argparse
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django  # noqa: E402
django.setup()

from django.conf import settings  # noqa: E402
from django.contrib.auth.hashers import check_password, make_password  # noqa: E402


def demostrar_hashing():
    print("=" * 72)
    print("ACTIVIDAD 3 — VERIFICACIÓN DE HASHERS SEGUROS EN DJANGO")
    print("=" * 72)
    print("PASSWORD_HASHERS configurados:")
    for idx, hasher in enumerate(settings.PASSWORD_HASHERS, start=1):
        print(f"  {idx}. {hasher}")

    clave_ejemplo = "DulceArteSegura2026!"
    hash_1 = make_password(clave_ejemplo)
    hash_2 = make_password(clave_ejemplo)

    algoritmo, iteraciones, salt, digest = hash_1.split("$", 3)
    print("\nDemostración práctica (sin guardar texto plano):")
    print(f"  Entrada (simulada): {'*' * len(clave_ejemplo)} (longitud {len(clave_ejemplo)})")
    print(f"  Hash #1 almacenado: {hash_1}")
    print(f"    - Algoritmo   : {algoritmo}")
    print(f"    - Iteraciones : {iteraciones}")
    print(f"    - Salt único  : {salt}")
    print(f"    - Resumen     : {digest[:24]}... ({len(digest)} chars)")
    print(f"  Hash #2 (misma clave): {hash_2}")
    print(f"  ¿Hash #1 == Hash #2? : {hash_1 == hash_2} (Falso gracias al salt aleatorio)")
    print(f"  ¿check_password OK?  : {check_password(clave_ejemplo, hash_1)}")
    print(f"  ¿Clave errónea OK?   : {check_password('ClaveIncorrecta', hash_1)}")


def probar_jwt_en_vivo(base_url: str, username: str, password: str):
    import requests

    base = base_url.rstrip("/")
    print("\n" + "=" * 72)
    print(f"ACTIVIDAD 1 — PRUEBA DE AUTENTICACIÓN JWT CONTRA {base}")
    print("=" * 72)

    unauth = requests.get(f"{base}/api/pedidos/", timeout=10)
    print(f"1) GET /api/pedidos/ sin token -> HTTP {unauth.status_code} (esperado 401/403)")

    tok_res = requests.post(
        f"{base}/api/token/",
        json={"username": username, "password": password},
        timeout=10,
    )
    print(f"2) POST /api/token/ -> HTTP {tok_res.status_code}")
    if tok_res.status_code != 200:
        print(f"   Detalle: {tok_res.text}")
        return

    tokens = tok_res.json()
    access = tokens["access"]
    print(f"   Access token (inicio): {access[:36]}...")

    auth_res = requests.get(
        f"{base}/api/pedidos/",
        headers={"Authorization": f"Bearer {access}"},
        timeout=10,
    )
    print(f"3) GET /api/pedidos/ con Bearer JWT -> HTTP {auth_res.status_code}")
    if auth_res.status_code == 200:
        data = auth_res.json()
        print(f"   Registros retornados desde PostgreSQL: {len(data)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verificación de Hashers y JWT Dulce Arte")
    parser.add_argument("--url", default="", help="URL base opcional para probar JWT en vivo")
    parser.add_argument("--username", default="", help="Usuario para prueba JWT")
    parser.add_argument("--password", default="", help="Contraseña para prueba JWT")
    args = parser.parse_args()

    demostrar_hashing()
    if args.url and args.username and args.password:
        probar_jwt_en_vivo(args.url, args.username, args.password)
