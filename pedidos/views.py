
import re

from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError, PermissionDenied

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

        try:
            return Cliente.objects.filter(usuario=user)
        except Exception:
            return Cliente.objects.none()

    def get_permissions(self):
        if self.action in ['create', 'destroy']:
            return [permissions.IsAdminUser()]

        return [permissions.IsAuthenticated()]


class PedidoViewSet(viewsets.ModelViewSet):
    queryset = Pedido.objects.select_related('cliente').all()
    serializer_class = PedidoSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if not user.is_authenticated:
            return Pedido.objects.none()

        if user.is_staff:
            return Pedido.objects.select_related(
                'cliente', 'despacho'
            ).all().order_by('-id')

        try:
            cliente = user.cliente

            return Pedido.objects.filter(
                cliente=cliente
            ).select_related(
                'cliente', 'despacho'
            ).order_by('-id')

        except Cliente.DoesNotExist:
            return Pedido.objects.none()

    def perform_create(self, serializer):
        user = self.request.user

        if not user.is_authenticated:
            raise PermissionDenied(
                "Debes iniciar sesión para realizar un pedido."
            )

        if user.is_staff:
            cliente = serializer.validated_data.get('cliente')

            if not cliente:
                raise ValidationError(
                    "Debes seleccionar un cliente."
                )

            serializer.save(cliente=cliente)
            return

        try:
            cliente = user.cliente

        except Cliente.DoesNotExist:
            raise ValidationError(
                "Tu usuario no tiene un perfil de cliente asociado."
            )

        serializer.save(cliente=cliente)

    @action(
        detail=True,
        methods=['patch', 'post'],
        permission_classes=[permissions.IsAdminUser]
    )
    def cambiar_estado(self, request, pk=None):

        pedido = self.get_object()
        nuevo_estado = request.data.get('estado')

        estados_validos = [
            estado[0] for estado in Pedido.ESTADOS
        ]

        if nuevo_estado not in estados_validos:
            return Response(
                {
                    "error": "Estado no válido.",
                    "opciones": estados_validos
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        pedido.estado = nuevo_estado
        pedido.save()

        despacho = getattr(pedido, 'despacho', None)

        if (
            nuevo_estado == 'LISTO'
            and despacho
            and despacho.estado == 'PENDIENTE'
        ):
            despacho.estado = 'EN_RUTA'
            despacho.save()

        return Response({
            "success": True,
            "pedido_id": pedido.id,
            "nuevo_estado": pedido.estado,
            "estado_display": pedido.get_estado_display()
        })

    @action(
        detail=False,
        methods=['get'],
        permission_classes=[permissions.AllowAny]
    )
    def rastreo(self, request):

        codigo = request.query_params.get(
            'codigo', ''
        ).strip()

        if not codigo:
            return Response(
                {"error": "Debe proporcionar un código o ID de pedido."},
                status=status.HTTP_400_BAD_REQUEST
            )

        matches = re.findall(r'\d+', codigo)

        if not matches:
            return Response(
                {"error": "Formato de código inválido."},
                status=status.HTTP_400_BAD_REQUEST
            )

        pedido_id = int(matches[-1])

        pedido = Pedido.objects.filter(
            id=pedido_id
        ).select_related(
            'cliente', 'despacho'
        ).first()

        if not pedido:
            return Response(
                {"error": f"No se encontró el pedido #{codigo}."},
                status=status.HTTP_404_NOT_FOUND
            )

        despacho = getattr(pedido, 'despacho', None)

        data = {
            "id": pedido.id,
            "code": f"DA-2026-{pedido.id}",
            "cliente": pedido.cliente.nombre,
            "descripcion": pedido.descripcion,
            "diseno": pedido.diseno,
            "fecha_entrega": (
                pedido.fecha_entrega.isoformat()
                if pedido.fecha_entrega else None
            ),
            "precio_total": float(pedido.precio_total),
            "estado": pedido.estado,
            "estado_display": pedido.get_estado_display(),
            "despacho": {
                "direccion": despacho.direccion,
                "estado": despacho.estado,
                "ruta": despacho.ruta
            } if despacho else None
        }

        return Response(data)


class DetallePedidoViewSet(viewsets.ModelViewSet):
    queryset = DetallePedido.objects.all()
    serializer_class = DetallePedidoSerializer

    def get_queryset(self):
        user = self.request.user

        if not user.is_authenticated:
            return DetallePedido.objects.none()

        if user.is_staff:
            return DetallePedido.objects.all()

        try:
            return DetallePedido.objects.filter(
                pedido__cliente=user.cliente
            )

        except Cliente.DoesNotExist:
            return DetallePedido.objects.none()

    def get_permissions(self):
        if self.request.method in permissions.SAFE_METHODS:
            return [permissions.IsAuthenticated()]

        return [permissions.IsAdminUser()]


class CotizacionViewSet(viewsets.ModelViewSet):
    queryset = Cotizacion.objects.all()
    serializer_class = CotizacionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if not user.is_authenticated:
            return Cotizacion.objects.none()

        if user.is_staff:
            return Cotizacion.objects.select_related(
                'cliente'
            ).all().order_by('-id')

        try:
            return Cotizacion.objects.filter(
                cliente=user.cliente
            ).order_by('-id')

        except Cliente.DoesNotExist:
            return Cotizacion.objects.none()

    def perform_create(self, serializer):
        user = self.request.user

        if not user.is_authenticated:
            raise PermissionDenied(
                "Debes iniciar sesión para solicitar una cotización."
            )

        if user.is_staff:
            cliente = serializer.validated_data.get('cliente')

            if not cliente:
                raise ValidationError(
                    "Debes seleccionar un cliente."
                )

            serializer.save(cliente=cliente)
            return

        try:
            cliente = user.cliente

        except Cliente.DoesNotExist:
            raise ValidationError(
                "Tu usuario no tiene un perfil de cliente asociado."
            )

        serializer.save(cliente=cliente)
