"""
Diseño de automatización de respaldo en Amazon RDS cada 7 horas (Actividad 8).

Contexto técnico:
    Amazon RDS no permite configurar nativamente respaldos automáticos con
    periodicidad exacta de 7 horas (solo ventana diaria cada 24h). Para cumplir
    un intervalo de 7 horas, se combina Amazon EventBridge Scheduler con una
    expresión `rate(7 hours)` que invoca esta función AWS Lambda, la cual crea
    un snapshot manual etiquetado y notifica por Amazon SNS.

Variables de entorno requeridas en AWS Lambda:
    - RDS_INSTANCE_ID : Identificador de la instancia RDS (ej. dulce-arte-pg)
    - SNS_TOPIC_ARN   : (Opcional) ARN del tópico SNS para notificación
"""
from datetime import datetime, timezone
import os
import boto3
from botocore.exceptions import ClientError


def lambda_handler(event, context):
    rds_client = boto3.client("rds")
    db_instance_id = os.environ["RDS_INSTANCE_ID"]
    sns_topic_arn = os.environ.get("SNS_TOPIC_ARN", "")

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    snapshot_id = f"{db_instance_id}-sched-7h-{timestamp}"

    try:
        response = rds_client.create_db_snapshot(
            DBSnapshotIdentifier=snapshot_id,
            DBInstanceIdentifier=db_instance_id,
            Tags=[
                {"Key": "Project", "Value": "DulceArte"},
                {"Key": "Schedule", "Value": "Every7Hours"},
                {"Key": "ManagedBy", "Value": "EventBridgeScheduler-Lambda"},
            ],
        )
        status = response["DBSnapshot"]["Status"]
        message = (
            f"Snapshot RDS iniciado correctamente.\n"
            f"Instancia: {db_instance_id}\n"
            f"Snapshot: {snapshot_id}\n"
            f"Estado inicial: {status}"
        )

        if sns_topic_arn:
            sns_client = boto3.client("sns")
            sns_client.publish(
                TopicArn=sns_topic_arn,
                Subject=f"[Dulce Arte] Respaldo RDS 7h iniciado: {snapshot_id}",
                Message=message,
            )

        return {"statusCode": 200, "snapshot_id": snapshot_id, "status": status}

    except ClientError as exc:
        error_msg = f"Error al crear snapshot {snapshot_id}: {exc}"
        if sns_topic_arn:
            boto3.client("sns").publish(
                TopicArn=sns_topic_arn,
                Subject=f"[Dulce Arte] ALERTA fallo respaldo RDS {db_instance_id}",
                Message=error_msg,
            )
        raise
