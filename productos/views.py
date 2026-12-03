from decimal import Decimal
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Ingrediente
from .serializers import IngredienteSerializer
from inventario.models import MovimientoInventario


class IngredienteViewSet(viewsets.ModelViewSet):
    queryset = Ingrediente.objects.filter(activo=True).order_by('nombre')
    serializer_class = IngredienteSerializer

    def get_permissions(self):
        if self.request.method in permissions.SAFE_METHODS:
            return [permissions.AllowAny()]
        return [permissions.IsAdminUser()]

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def reabastecer(self, request, pk=None):
        ingrediente = self.get_object()
        cantidad_raw = request.data.get('cantidad')
        motivo = request.data.get('motivo', 'Reabastecimiento regular de taller')

        if not cantidad_raw:
            return Response({"error": "Debe indicar la cantidad a reabastecer."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            cantidad = Decimal(str(cantidad_raw))
            if cantidad <= 0:
                raise ValueError()
        except (ValueError, TypeError):
            return Response({"error": "La cantidad debe ser un número positivo."}, status=status.HTTP_400_BAD_REQUEST)

        # Actualizar stock
        ingrediente.stock_actual += cantidad
        ingrediente.save()

        # Registrar movimiento de inventario en PostgreSQL
        MovimientoInventario.objects.create(
            ingrediente=ingrediente,
            tipo='ENTRADA',
            cantidad=cantidad,
            motivo=f"{motivo} (+{cantidad} {ingrediente.unidad_medida})"
        )

        return Response({
            "success": True,
            "id": ingrediente.id,
            "nombre": ingrediente.nombre,
            "nuevo_stock": float(ingrediente.stock_actual),
            "unidad": ingrediente.unidad_medida,
            "mensaje": f"Se reabastecieron {cantidad} {ingrediente.unidad_medida} de {ingrediente.nombre} con éxito."
        })
