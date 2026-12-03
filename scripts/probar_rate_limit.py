"""
Prueba reproducible de Rate Limiting / Throttling en Amazon API Gateway (Actividad 4 / P6).

Uso:
    python scripts/probar_rate_limit.py --url https://TU_API_ID.execute-api.us-east-1.amazonaws.com/prod/api/ingredientes/ --total 15

Nota: API Gateway aplica throttling mediante token bucket (p. ej. rate=2 req/s, burst=5).
"""
import argparse
from collections import Counter
import time

import requests


def run_rate_limit_test(url: str, total: int, delay: float, token: str = "") -> None:
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    counts = Counter()
    print(f"Enviando {total} solicitudes a: {url} (intervalo={delay}s)\n")
    start_all = time.perf_counter()

    for i in range(1, total + 1):
        t0 = time.perf_counter()
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            elapsed_ms = (time.perf_counter() - t0) * 1000
            counts[resp.status_code] += 1
            estado = "THROTTLED (Rate Limit)" if resp.status_code == 429 else "OK / Respuesta"
            print(f"  [{i:02d}/{total:02d}] HTTP {resp.status_code} ({elapsed_ms:6.1f} ms) - {estado}")
        except requests.RequestException as exc:
            counts["ERROR"] += 1
            print(f"  [{i:02d}/{total:02d}] ERROR de red: {exc}")

        if delay > 0 and i < total:
            time.sleep(delay)

    total_time = time.perf_counter() - start_all
    print("\n--- Resumen ---")
    print(f"Tiempo total: {total_time:.2f} s")
    for code, qty in counts.items():
        print(f"  HTTP {code}: {qty} solicitudes")
    if counts.get(429, 0) > 0:
        print("\nResultado: Rate limiting verificado (se recibieron respuestas HTTP 429 Too Many Requests).")
    else:
        print("\nNota: No se observaron HTTP 429. Verifica que la etapa de API Gateway tenga configurado rate=2 y burst=5 y envía ráfaga sin pausa (--delay 0).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Prueba de Rate Limiting en API Gateway")
    parser.add_argument("--url", required=True, help="URL pública expuesta en Amazon API Gateway")
    parser.add_argument("--total", type=int, default=15, help="Cantidad de solicitudes en ráfaga")
    parser.add_argument("--delay", type=float, default=0.0, help="Pausa en segundos entre solicitudes (0 = ráfaga)")
    parser.add_argument("--token", default="", help="Token JWT opcional (Bearer)")
    args = parser.parse_args()
    run_rate_limit_test(args.url, args.total, args.delay, args.token)
