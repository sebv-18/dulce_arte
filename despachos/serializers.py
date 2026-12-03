from rest_framework import serializers
from .models import Despacho


class DespachoSerializer(serializers.ModelSerializer):
    pedido_descripcion = serializers.ReadOnlyField(source='pedido.descripcion')

    class Meta:
        model = Despacho
        fields = '__all__'

    def validate_direccion(self, value):
        cleaned = value.strip()
        if len(cleaned) < 5:
            raise serializers.ValidationError("La dirección de despacho debe tener al menos 5 caracteres.")
        return cleaned
