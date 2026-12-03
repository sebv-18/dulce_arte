from rest_framework import viewsets, permissions
from .models import MovimientoInventario
from .serializers import MovimientoInventarioSerializer


class MovimientoInventarioViewSet(viewsets.ModelViewSet):
    queryset = MovimientoInventario.objects.select_related('ingrediente', 'pedido').all().order_by('-fecha')
    serializer_class = MovimientoInventarioSerializer
    permission_classes = [permissions.IsAdminUser]
