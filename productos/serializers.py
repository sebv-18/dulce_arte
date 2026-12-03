
from decimal import Decimal
from rest_framework import serializers
from .models import Ingrediente


class IngredienteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ingrediente
        fields = '__all__'

    def validate_nombre(self, value):
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise serializers.ValidationError("El nombre del ingrediente debe tener al menos 2 caracteres.")
        return cleaned

    def validate_stock_actual(self, value):
        if value is None or value < Decimal('0'):
            raise serializers.ValidationError("El stock actual no puede ser negativo.")
        return value

    def validate_stock_minimo(self, value):
        if value is None or value < Decimal('0'):
            raise serializers.ValidationError("El stock mínimo no puede ser negativo.")
        return value
