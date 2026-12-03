from decimal import Decimal
from django.test import TestCase, Client as HttpClient
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
import json

from pedidos.models import Cliente, Pedido
from productos.models import Ingrediente
from despachos.models import Despacho
from inventario.models import MovimientoInventario


class DulceArteAuthAndPersistenceTests(TestCase):
    def setUp(self):
        self.client = HttpClient()

        # Admin user
        self.admin_user = User.objects.create_superuser(
            username='admin_test',
            email='admin@dulcearte.cl',
            password='AdminPassword123!'
        )

        # Standard client user
        self.client_user = User.objects.create_user(
            username='cliente_test',
            email='cliente@email.com',
            password='ClientPassword123!'
        )
        self.cliente_obj = Cliente.objects.create(
            usuario=self.client_user,
            nombre='Camila Soto Lyon',
            telefono='+56987654321',
            correo='cliente@email.com'
        )

        # Sample ingredient
        self.ingrediente = Ingrediente.objects.create(
            nombre='Harina de Almendras Finas',
            unidad_medida='Kg',
            stock_actual=Decimal('10.0'),
            stock_minimo=Decimal('5.0')
        )

        # Sample order
        self.pedido = Pedido.objects.create(
            cliente=self.cliente_obj,
            descripcion='Torta de Chocolate Belga 20 porciones',
            diseno='Fondo ivory y flores naturales',
            fecha_entrega=timezone.now() + timedelta(days=2),
            precio_total=Decimal('45000.00'),
            estado='RECIBIDO'
        )

        # Sample dispatch
        self.despacho = Despacho.objects.create(
            pedido=self.pedido,
            direccion='Av. Vitacura 2000, Santiago',
            ruta='Zona Oriente Climatizada',
            estado='PENDIENTE'
        )

    def test_01_registro_crea_usuario_y_cliente(self):
        """Comprueba que el registro cree un usuario en Django y un Cliente en PostgreSQL."""
        payload = {
            'nombre': 'Martina Valenzuela',
            'username': 'martinav',
            'correo': 'martina@email.com',
            'telefono': '+56911223344',
            'password1': 'DulceArte2026!',
            'password2': 'DulceArte2026!'
        }

        response = self.client.post(
            '/registro/',
            data=json.dumps(payload),
            content_type='application/json'
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data.get('success'))

        # Verificar existencia en Django auth User
        user = User.objects.filter(username='martinav').first()
        self.assertIsNotNone(user)
        self.assertEqual(user.email, 'martina@email.com')
        self.assertTrue(user.check_password('DulceArte2026!'))

        # Verificar existencia en modelo Cliente y su relación con usuario
        cliente = Cliente.objects.filter(usuario=user).first()
        self.assertIsNotNone(cliente)
        self.assertEqual(cliente.nombre, 'Martina Valenzuela')
        self.assertEqual(cliente.telefono, '+56911223344')
        self.assertEqual(cliente.correo, 'martina@email.com')

    def test_02_inicio_sesion_correcto_e_incorrecto(self):
        """Comprueba que el login funcione y rechace credenciales inválidas."""
        # Intento con contraseña incorrecta
        res_fail = self.client.post(
            '/login/',
            data=json.dumps({'username': 'cliente_test', 'password': 'WrongPassword'}),
            content_type='application/json'
        )
        self.assertEqual(res_fail.status_code, 401)
        self.assertFalse(res_fail.json().get('success'))

        # Intento con credenciales correctas
        res_ok = self.client.post(
            '/login/',
            data=json.dumps({'username': 'cliente_test', 'password': 'ClientPassword123!'}),
            content_type='application/json'
        )
        self.assertEqual(res_ok.status_code, 200)
        data = res_ok.json()
        self.assertTrue(data.get('success'))
        self.assertEqual(data.get('redirect'), '/')

    def test_03_cliente_no_puede_entrar_al_panel_administrativo(self):
        """Comprueba que un cliente normal reciba 403 Forbidden al intentar acceder al panel administrativo."""
        self.client.login(username='cliente_test', password='ClientPassword123!')
        response = self.client.get('/panel/')
        self.assertEqual(response.status_code, 403)

    def test_04_administrador_puede_acceder_al_panel(self):
        """Comprueba que un usuario administrador con is_staff pueda acceder a su panel."""
        self.client.login(username='admin_test', password='AdminPassword123!')
        response = self.client.get('/panel/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'panel/inicio.html')

    def test_05_cierre_de_sesion_seguro_post(self):
        """Comprueba el cierre de sesión mediante POST."""
        self.client.login(username='cliente_test', password='ClientPassword123!')
        res_logout = self.client.post('/logout/', content_type='application/json')
        self.assertEqual(res_logout.status_code, 200)
        # Verificar que la sesión fue cerrada
        res_check = self.client.get('/api/auth/me/')
        self.assertFalse(res_check.json().get('isLoggedIn'))

    def test_06_pedidos_se_consultan_desde_base_de_datos(self):
        """Comprueba que los pedidos se consulten desde PostgreSQL y respeten la separación de clientes."""
        self.client.login(username='cliente_test', password='ClientPassword123!')
        response = self.client.get('/api/pedidos/')
        self.assertEqual(response.status_code, 200)
        pedidos = response.json()
        self.assertEqual(len(pedidos), 1)
        self.assertEqual(pedidos[0]['id'], self.pedido.id)
        self.assertEqual(pedidos[0]['cliente_nombre'], 'Camila Soto Lyon')

    def test_07_persistencia_cambio_estado_kanban(self):
        """Comprueba que el cambio de estado de un pedido persista en la base de datos."""
        self.client.login(username='admin_test', password='AdminPassword123!')
        response = self.client.post(
            f'/api/pedidos/{self.pedido.id}/cambiar_estado/',
            data=json.dumps({'estado': 'PREPARACION'}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)

        # Recargar desde PostgreSQL
        self.pedido.refresh_from_db()
        self.assertEqual(self.pedido.estado, 'PREPARACION')

    def test_08_persistencia_reabastecimiento_e_inventario(self):
        """Comprueba que el reabastecimiento actualice el stock y registre un MovimientoInventario."""
        self.client.login(username='admin_test', password='AdminPassword123!')
        stock_inicial = self.ingrediente.stock_actual

        response = self.client.post(
            f'/api/ingredientes/{self.ingrediente.id}/reabastecer/',
            data=json.dumps({'cantidad': 5.5, 'motivo': 'Prueba de stock'}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)

        # Recargar ingrediente
        self.ingrediente.refresh_from_db()
        self.assertEqual(self.ingrediente.stock_actual, stock_inicial + Decimal('5.5'))

        # Verificar que el movimiento quedó registrado en PostgreSQL
        movimiento = MovimientoInventario.objects.filter(ingrediente=self.ingrediente).first()
        self.assertIsNotNone(movimiento)
        self.assertEqual(movimiento.tipo, 'ENTRADA')
        self.assertEqual(movimiento.cantidad, Decimal('5.5'))

    def test_09_persistencia_despacho_y_firma(self):
        """Comprueba que la firma de entrega persista el despacho como ENTREGADO y el pedido como LISTO."""
        self.client.login(username='admin_test', password='AdminPassword123!')
        response = self.client.post(
            f'/api/despachos/{self.despacho.id}/firmar_entrega/',
            data=json.dumps({'receptor': 'Camila Soto (Firma Conforme)'}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)

        self.despacho.refresh_from_db()
        self.pedido.refresh_from_db()
        self.assertEqual(self.despacho.estado, 'ENTREGADO')
        self.assertEqual(self.despacho.firma_receptor, 'Camila Soto (Firma Conforme)')
        self.assertEqual(self.pedido.estado, 'LISTO')

    def test_10_rastreo_pedido_por_codigo(self):
        """Comprueba que el rastreador consulte y retorne datos reales desde la base de datos."""
        response = self.client.get(f'/api/pedidos/rastreo/?codigo=DA-2026-{self.pedido.id}')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['id'], self.pedido.id)
        self.assertEqual(data['cliente'], 'Camila Soto Lyon')
        self.assertEqual(data['estado'], 'RECIBIDO')
