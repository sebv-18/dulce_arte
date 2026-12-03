from decimal import Decimal
from rest_framework import serializers
from .models import Cliente, Pedido, DetallePedido, Cotizacion


class ClienteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cliente
        fields = '__all__'

    def validate_nombre(self, value):
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise serializers.ValidationError("El nombre del cliente debe tener al menos 2 caracteres.")
        return cleaned

    def validate_telefono(self, value):
        cleaned = value.strip()
        if len(cleaned) < 7:
            raise serializers.ValidationError("Ingresa un teléfono de contacto válido.")
        return cleaned


class PedidoSerializer(serializers.ModelSerializer):
    cliente_nombre = serializers.ReadOnlyField(source='cliente.nombre')
    cliente_telefono = serializers.ReadOnlyField(source='cliente.telefono')
    cliente_correo = serializers.ReadOnlyField(source='cliente.correo')
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)
    despacho_estado = serializers.SerializerMethodField()

    class Meta:
        model = Pedido
        fields = '__all__'
        extra_kwargs = {
            'cliente': {'required': False}
        }

    def get_despacho_estado(self, obj):
        return getattr(obj, 'despacho', None).estado if hasattr(obj, 'despacho') else None

    def validate_descripcion(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("La descripción del pedido no puede estar vacía.")
        return cleaned

    def validate_precio_total(self, value):
        if value is None or value <= Decimal('0'):
            raise serializers.ValidationError("El precio total debe ser mayor a 0.")
        return value


class DetallePedidoSerializer(serializers.ModelSerializer):
    ingrediente_nombre = serializers.ReadOnlyField(source='ingrediente.nombre')
    unidad_medida = serializers.ReadOnlyField(source='ingrediente.unidad_medida')

    class Meta:
        model = DetallePedido
        fields = '__all__'

    def validate_cantidad(self, value):
        if value is None or value <= Decimal('0'):
            raise serializers.ValidationError("La cantidad del ingrediente debe ser mayor a 0.")
        return value


class CotizacionSerializer(serializers.ModelSerializer):
    cliente_nombre = serializers.ReadOnlyField(source='cliente.nombre')

    class Meta:
        model = Cotizacion
        fields = '__all__'
        extra_kwargs = {
            'cliente': {'required': False}
        }

    def validate_descripcion(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("La descripción de la cotización es obligatoria.")
        return cleaned

    def validate_precio_estimado(self, value):
        if value is None or value <= Decimal('0'):
            raise serializers.ValidationError("El precio estimado debe ser mayor a 0.")
        return value
