from decimal import Decimal
from rest_framework import serializers
from .models import MovimientoInventario


class MovimientoInventarioSerializer(serializers.ModelSerializer):
    ingrediente_nombre = serializers.ReadOnlyField(source='ingrediente.nombre')

    class Meta:
        model = MovimientoInventario
        fields = '__all__'

    def validate_cantidad(self, value):
        if value is None or value <= Decimal('0'):
            raise serializers.ValidationError("La cantidad del movimiento debe ser mayor a 0.")
        return value

    def validate_motivo(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("El motivo del movimiento es obligatorio.")
        return cleaned
