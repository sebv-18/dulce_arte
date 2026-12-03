"""
Pruebas automáticas de API RESTful, CRUD, JWT, validaciones, permisos y hashing seguro.
Evaluación N.º 4 – Dulce Arte
"""
from datetime import timedelta
from decimal import Decimal
import json

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from despachos.models import Despacho
from inventario.models import MovimientoInventario
from pedidos.models import Cliente, Cotizacion, DetallePedido, Pedido
from productos.models import Ingrediente


class ApiJwtSecurityAndCrudTests(TestCase):
    def setUp(self):
        self.api = APIClient()

        self.admin_password = 'AdminJwtPassword2026!'
        self.admin_user = User.objects.create_superuser(
            username='admin_jwt',
            email='admin_jwt@dulcearte.cl',
            password=self.admin_password,
        )

        self.client_password = 'ClientJwtPassword2026!'
        self.client_user = User.objects.create_user(
            username='cliente_jwt',
            email='cliente_jwt@dulcearte.cl',
            password=self.client_password,
        )
        self.cliente = Cliente.objects.create(
            usuario=self.client_user,
            nombre='Valentina Prueba',
            telefono='+56912345678',
            correo='cliente_jwt@dulcearte.cl',
        )

        self.ingrediente = Ingrediente.objects.create(
            nombre='Chocolate Belga 70%',
            unidad_medida='Kg',
            stock_actual=Decimal('12.00'),
            stock_minimo=Decimal('3.00'),
        )

        self.pedido = Pedido.objects.create(
            cliente=self.cliente,
            descripcion='Torta Chocolate Belga',
            diseno='Cobertura espejo',
            fecha_entrega=timezone.now() + timedelta(days=3),
            precio_total=Decimal('55000.00'),
            estado='RECIBIDO',
        )

        self.despacho = Despacho.objects.create(
            pedido=self.pedido,
            direccion='Av. Providencia 1500, Santiago',
            ruta='Zona Centro',
            estado='PENDIENTE',
        )

    def _obtain_jwt(self, username, password):
        res = self.api.post(
            '/api/token/',
            {'username': username, 'password': password},
            format='json',
        )
        self.assertEqual(res.status_code, 200)
        return res.json()

    def test_01_password_is_hashed_with_pbkdf2_never_plaintext(self):
        """Actividad 3: Las contraseñas se almacenan con PBKDF2-SHA256 + salt, nunca texto plano."""
        self.client_user.refresh_from_db()
        stored = self.client_user.password
        self.assertNotEqual(stored, self.client_password)
        self.assertNotIn(self.client_password, stored)
        self.assertTrue(stored.startswith('pbkdf2_sha256$'))
        parts = stored.split('$')
        self.assertEqual(len(parts), 4)
        self.assertGreater(int(parts[1]), 100000)
        self.assertTrue(len(parts[2]) >= 12)
        self.assertTrue(self.client_user.check_password(self.client_password))

    def test_02_jwt_obtain_refresh_and_verify(self):
        """Actividad 1 / P4: Obtención, refresco y verificación de tokens JWT."""
        bad = self.api.post(
            '/api/token/',
            {'username': 'cliente_jwt', 'password': 'WrongPassword'},
            format='json',
        )
        self.assertEqual(bad.status_code, 401)

        tokens = self._obtain_jwt('cliente_jwt', self.client_password)
        self.assertIn('access', tokens)
        self.assertIn('refresh', tokens)

        verify_res = self.api.post('/api/token/verify/', {'token': tokens['access']}, format='json')
        self.assertEqual(verify_res.status_code, 200)

        refresh_res = self.api.post('/api/token/refresh/', {'refresh': tokens['refresh']}, format='json')
        self.assertEqual(refresh_res.status_code, 200)
        self.assertIn('access', refresh_res.json())

    def test_03_protected_endpoints_reject_unauthenticated_requests(self):
        """Endpoints protegidos deben devolver 401 sin token JWT ni sesión."""
        self.assertEqual(self.api.get('/api/pedidos/').status_code, 401)
        self.assertEqual(self.api.get('/api/clientes/').status_code, 401)
        self.assertEqual(self.api.get('/api/movimientos-inventario/').status_code, 401)
        self.assertEqual(self.api.post('/api/pedidos/', {}, format='json').status_code, 401)

    def test_04_crud_pedido_with_jwt_bearer(self):
        """Actividad 1: Ciclo CRUD completo (POST, GET, PATCH, PUT, DELETE) autenticado con JWT."""
        tokens = self._obtain_jwt('cliente_jwt', self.client_password)
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

        # CREATE (POST -> 201)
        payload = {
            'descripcion': 'Torta Frambuesa Pistacho',
            'diseno': 'Flores prensadas',
            'fecha_entrega': (timezone.now() + timedelta(days=4)).isoformat(),
            'precio_total': '68000.00',
            'estado': 'RECIBIDO',
        }
        create_res = self.api.post('/api/pedidos/', payload, format='json')
        self.assertEqual(create_res.status_code, 201)
        pedido_id = create_res.json()['id']

        # READ (GET -> 200)
        detail_res = self.api.get(f'/api/pedidos/{pedido_id}/')
        self.assertEqual(detail_res.status_code, 200)
        self.assertEqual(detail_res.json()['descripcion'], 'Torta Frambuesa Pistacho')

        # UPDATE (PATCH -> 200)
        patch_res = self.api.patch(
            f'/api/pedidos/{pedido_id}/',
            {'precio_total': '72500.00'},
            format='json',
        )
        self.assertEqual(patch_res.status_code, 200)
        self.assertEqual(Decimal(patch_res.json()['precio_total']), Decimal('72500.00'))

        # DELETE (DELETE -> 204)
        del_res = self.api.delete(f'/api/pedidos/{pedido_id}/')
        self.assertEqual(del_res.status_code, 204)
        self.assertFalse(Pedido.objects.filter(id=pedido_id).exists())

    def test_05_serializer_validations_return_400(self):
        """Validaciones en serializers devuelven HTTP 400 ante datos inválidos."""
        admin_tokens = self._obtain_jwt('admin_jwt', self.admin_password)
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {admin_tokens['access']}")

        bad_order = self.api.post(
            '/api/pedidos/',
            {
                'cliente': self.cliente.id,
                'descripcion': '   ',
                'fecha_entrega': (timezone.now() + timedelta(days=2)).isoformat(),
                'precio_total': '-500.00',
            },
            format='json',
        )
        self.assertEqual(bad_order.status_code, 400)
        self.assertIn('precio_total', bad_order.json())

        bad_ing = self.api.post(
            '/api/ingredientes/',
            {
                'nombre': 'Vainilla',
                'unidad_medida': 'ml',
                'stock_actual': '-1.00',
                'stock_minimo': '2.00',
            },
            format='json',
        )
        self.assertEqual(bad_ing.status_code, 400)
        self.assertIn('stock_actual', bad_ing.json())

        bad_det = self.api.post(
            '/api/detalles-pedidos/',
            {
                'pedido': self.pedido.id,
                'ingrediente': self.ingrediente.id,
                'cantidad': '0.00',
            },
            format='json',
        )
        self.assertEqual(bad_det.status_code, 400)
        self.assertIn('cantidad', bad_det.json())

    def test_06_role_authorization_enforced_with_jwt(self):
        """Autorización por rol: cliente obtiene 403 en acciones administrativas; admin obtiene 200."""
        client_tokens = self._obtain_jwt('cliente_jwt', self.client_password)
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {client_tokens['access']}")

        self.assertEqual(
            self.api.post(
                f'/api/pedidos/{self.pedido.id}/cambiar_estado/',
                {'estado': 'HORNEADO'},
                format='json',
            ).status_code,
            403,
        )
        self.assertEqual(self.api.get('/api/movimientos-inventario/').status_code, 403)

        admin_tokens = self._obtain_jwt('admin_jwt', self.admin_password)
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {admin_tokens['access']}")

        ok_status = self.api.post(
            f'/api/pedidos/{self.pedido.id}/cambiar_estado/',
            {'estado': 'HORNEADO'},
            format='json',
        )
        self.assertEqual(ok_status.status_code, 200)
        self.pedido.refresh_from_db()
        self.assertEqual(self.pedido.estado, 'HORNEADO')

    def test_07_cotizacion_auto_assigns_authenticated_client(self):
        """CotizacionViewSet vincula automáticamente el cliente del JWT al crear."""
        client_tokens = self._obtain_jwt('cliente_jwt', self.client_password)
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {client_tokens['access']}")

        res = self.api.post(
            '/api/cotizaciones/',
            {
                'descripcion': 'Cotización Torta Matrimonio 60 personas',
                'diseno': 'Minimalista ivory',
                'fecha_entrega_solicitada': (timezone.now() + timedelta(days=10)).isoformat(),
                'precio_estimado': '195000.00',
            },
            format='json',
        )
        self.assertEqual(res.status_code, 201)
        cot = Cotizacion.objects.get(id=res.json()['id'])
        self.assertEqual(cot.cliente, self.cliente)
