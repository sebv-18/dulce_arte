import re
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Cliente, Pedido, DetallePedido, Cotizacion
from .serializers import (
    ClienteSerializer,
    PedidoSerializer,
    DetallePedidoSerializer,
    CotizacionSerializer
)


class ClienteViewSet(viewsets.ModelViewSet):
    queryset = Cliente.objects.all()
    serializer_class = ClienteSerializer

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return Cliente.objects.none()
        if user.is_staff:
            return Cliente.objects.all().order_by('nombre')
        if hasattr(user, 'cliente'):
            return Cliente.objects.filter(usuario=user)
        return Cliente.objects.none()

    def get_permissions(self):
        if self.action in ['create', 'destroy']:
            return [permissions.IsAdminUser()]
        return [permissions.IsAuthenticated()]


class PedidoViewSet(viewsets.ModelViewSet):
    queryset = Pedido.objects.select_related('cliente').all()
    serializer_class = PedidoSerializer

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return Pedido.objects.none()
        if user.is_staff:
            return Pedido.objects.select_related('cliente', 'despacho').all().order_by('-id')
        if hasattr(user, 'cliente'):
            return Pedido.objects.filter(cliente=user.cliente).select_related('cliente', 'despacho').order_by('-id')
        return Pedido.objects.none()

    def perform_create(self, serializer):
        user = self.request.user
        if user.is_authenticated and hasattr(user, 'cliente') and not user.is_staff:
            serializer.save(cliente=user.cliente)
        elif 'cliente' in serializer.validated_data:
            serializer.save()
        elif user.is_authenticated and hasattr(user, 'cliente'):
            serializer.save(cliente=user.cliente)
        else:
            # Fallback for admin or default client if needed
            primer_cliente = Cliente.objects.first()
            serializer.save(cliente=primer_cliente)

    @action(detail=True, methods=['patch', 'post'])
    def cambiar_estado(self, request, pk=None):
        if not request.user.is_staff:
            return Response(
                {"error": "Solo el personal administrativo o de cocina puede cambiar el estado de pedidos."},
                status=status.HTTP_403_FORBIDDEN
            )

        pedido = self.get_object()
        nuevo_estado = request.data.get('estado')
        estados_validos = [e[0] for e in Pedido.ESTADOS]

        if nuevo_estado not in estados_validos:
            return Response(
                {"error": f"Estado no válido. Opciones: {estados_validos}"},
                status=status.HTTP_400_BAD_REQUEST
            )

        pedido.estado = nuevo_estado
        pedido.save()

        # Si el pedido pasa a LISTO y tiene despacho, mantener sincronizado si aplica
        if nuevo_estado == 'LISTO' and hasattr(pedido, 'despacho') and pedido.despacho.estado == 'PENDIENTE':
            pedido.despacho.estado = 'EN_RUTA'
            pedido.despacho.save()

        return Response({
            "success": True,
            "pedido_id": pedido.id,
            "nuevo_estado": pedido.estado,
            "estado_display": pedido.get_estado_display()
        })

    @action(detail=False, methods=['get'], permission_classes=[permissions.AllowAny])
    def rastreo(self, request):
        codigo = request.query_params.get('codigo', '').strip()
        if not codigo:
            return Response({"error": "Debe proporcionar un código o ID de pedido."}, status=status.HTTP_400_BAD_REQUEST)

        # Extraer el ID numérico final (ej: DA-2026-8842 -> 8842 o 8842 -> 8842)
        matches = re.findall(r'\d+', codigo)
        if not matches:
            return Response({"error": "Formato de código inválido."}, status=status.HTTP_400_BAD_REQUEST)

        pedido_id = int(matches[-1])
        pedido = Pedido.objects.filter(id=pedido_id).select_related('cliente', 'despacho').first()

        if not pedido:
            return Response({"error": f"No se encontró ningún pedido con código #{codigo}."}, status=status.HTTP_404_NOT_FOUND)

        data = {
            "id": pedido.id,
            "code": f"DA-2026-{pedido.id}",
            "cliente": pedido.cliente.nombre,
            "descripcion": pedido.descripcion,
            "diseno": pedido.diseno,
            "fecha_entrega": pedido.fecha_entrega.isoformat() if pedido.fecha_entrega else None,
            "precio_total": float(pedido.precio_total),
            "estado": pedido.estado,
            "estado_display": pedido.get_estado_display(),
            "despacho": {
                "direccion": pedido.despacho.direccion,
                "estado": pedido.despacho.estado,
                "ruta": pedido.despacho.ruta
            } if hasattr(pedido, 'despacho') else None
        }
        return Response(data)


class DetallePedidoViewSet(viewsets.ModelViewSet):
    queryset = DetallePedido.objects.all()
    serializer_class = DetallePedidoSerializer

    def get_permissions(self):
        if self.request.method in permissions.SAFE_METHODS:
            return [permissions.IsAuthenticated()]
        return [permissions.IsAdminUser()]


class CotizacionViewSet(viewsets.ModelViewSet):
    queryset = Cotizacion.objects.all()
    serializer_class = CotizacionSerializer

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return Cotizacion.objects.none()
        if user.is_staff:
            return Cotizacion.objects.select_related('cliente').all().order_by('-id')
        if hasattr(user, 'cliente'):
            return Cotizacion.objects.filter(cliente=user.cliente).order_by('-id')
        return Cotizacion.objects.none()

    def perform_create(self, serializer):
        user = self.request.user
        if user.is_authenticated and hasattr(user, 'cliente') and not user.is_staff:
            serializer.save(cliente=user.cliente)
        elif 'cliente' in serializer.validated_data:
            serializer.save()
        elif user.is_authenticated and hasattr(user, 'cliente'):
            serializer.save(cliente=user.cliente)
        else:
            primer_cliente = Cliente.objects.first()
            serializer.save(cliente=primer_cliente)
