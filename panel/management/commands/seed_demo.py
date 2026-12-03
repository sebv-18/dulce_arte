"""
Comando de gestión: python manage.py seed_demo
Crea/actualiza usuarios demo y datos de ejemplo para el sistema Dulce Arte.
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.db import transaction
from pedidos.models import Cliente, Pedido
from productos.models import Ingrediente
from despachos.models import Despacho
from inventario.models import MovimientoInventario
from decimal import Decimal
import datetime


class Command(BaseCommand):
    help = 'Inicializa la base de datos con usuarios demo y datos de ejemplo para Dulce Arte'

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE('🍰 Iniciando seed de Dulce Arte...'))

        with transaction.atomic():
            # --- Usuario Admin ---
            admin, created = User.objects.update_or_create(
                username='admin',
                defaults={
                    'email': 'admin@dulcearte.cl',
                    'first_name': 'Chef',
                    'last_name': 'Administrador',
                    'is_staff': True,
                    'is_superuser': True,
                    'is_active': True,
                }
            )
            admin.set_password('123456')
            admin.save()
            verb = 'Creado' if created else 'Actualizado'
            self.stdout.write(self.style.SUCCESS(f'  ✅ {verb} usuario admin (is_staff=True, is_superuser=True) — contraseña: 123456'))

            # --- Usuario Camila Soto ---
            camila_user, created = User.objects.update_or_create(
                username='camilasoto',
                defaults={
                    'email': 'camila.soto@gmail.com',
                    'first_name': 'Camila',
                    'last_name': 'Soto Lyon',
                    'is_staff': False,
                    'is_superuser': False,
                    'is_active': True,
                }
            )
            camila_user.set_password('123456')
            camila_user.save()
            verb = 'Creado' if created else 'Actualizado'
            self.stdout.write(self.style.SUCCESS(f'  ✅ {verb} usuario camilasoto — contraseña: 123456'))

            # --- Cliente Camila ---
            camila_cliente, created = Cliente.objects.update_or_create(
                correo='camila.soto@gmail.com',
                defaults={
                    'nombre': 'Camila Soto Lyon',
                    'telefono': '+56 9 8452 1190',
                    'usuario': camila_user,
                    'activo': True,
                }
            )
            verb = 'Creado' if created else 'Actualizado'
            self.stdout.write(self.style.SUCCESS(f'  ✅ {verb} Cliente: Camila Soto Lyon → vinculado a camilasoto'))

            # --- Ingredientes base ---
            ingredientes_data = [
                ('Harina de Trigo Premium', 'kg', Decimal('15.0'), Decimal('3.0')),
                ('Mantequilla Sin Sal', 'kg', Decimal('8.5'), Decimal('2.0')),
                ('Azúcar Flor', 'kg', Decimal('12.0'), Decimal('3.0')),
                ('Huevos Frescos', 'unidad', Decimal('48.0'), Decimal('12.0')),
                ('Crema de Leche 35%', 'litro', Decimal('6.0'), Decimal('2.0')),
                ('Chocolate Belga 70%', 'kg', Decimal('4.5'), Decimal('1.0')),
                ('Vainilla Bourbon', 'ml', Decimal('200.0'), Decimal('50.0')),
                ('Levadura Seca', 'gr', Decimal('500.0'), Decimal('100.0')),
                ('Sal Marina Fina', 'gr', Decimal('800.0'), Decimal('200.0')),
                ('Colorantes Naturales', 'ml', Decimal('350.0'), Decimal('80.0')),
            ]
            ing_count = 0
            for nombre, unidad, stock, minimo in ingredientes_data:
                ing, created = Ingrediente.objects.update_or_create(
                    nombre=nombre,
                    defaults={
                        'unidad_medida': unidad,
                        'stock_actual': stock,
                        'stock_minimo': minimo,
                        'activo': True,
                    }
                )
                if created:
                    ing_count += 1
            self.stdout.write(self.style.SUCCESS(f'  ✅ {ing_count} nuevos ingredientes creados (total: {Ingrediente.objects.count()})'))

            # --- Otros clientes demo ---
            otros_clientes = [
                ('María González Reyes', '+56 9 7823 4561', 'maria.gonzalez@gmail.com'),
                ('Roberto Hernández Vega', '+56 9 6534 2187', 'roberto.h@outlook.com'),
                ('Valentina Torres Silva', '+56 9 5412 8903', 'vale.torres@gmail.com'),
                ('Andrés Muñoz Castro', '+56 9 4523 6718', 'andres.mc@hotmail.com'),
            ]
            cl_count = 0
            for nombre, telefono, correo in otros_clientes:
                cl, created = Cliente.objects.update_or_create(
                    correo=correo,
                    defaults={'nombre': nombre, 'telefono': telefono, 'activo': True}
                )
                if created:
                    cl_count += 1
            self.stdout.write(self.style.SUCCESS(f'  ✅ {cl_count} nuevos clientes demo (total: {Cliente.objects.count()})'))

            # --- Pedidos demo ---
            estados = ['recibido', 'preparacion', 'horneado', 'calidad', 'listo', 'entregado']
            pedidos_data = [
                (camila_cliente, 'Torta Tres Leches personalizada con rosas de azúcar', '2026-12-15', Decimal('45000')),
                (camila_cliente, 'Cupcakes de Red Velvet x24 con frosting de queso crema', '2026-12-10', Decimal('28000')),
            ]
            # Obtener todos los clientes para los pedidos extras
            todos_clientes = list(Cliente.objects.all())
            pedidos_extra = [
                (todos_clientes[1] if len(todos_clientes) > 1 else camila_cliente, 'Torta de Cumpleaños temática Frozen x4 pisos', '2026-12-20', Decimal('65000')),
                (todos_clientes[2] if len(todos_clientes) > 2 else camila_cliente, 'Macarons surtidos x36 unidades (12 sabores)', '2026-12-08', Decimal('38000')),
                (todos_clientes[3] if len(todos_clientes) > 3 else camila_cliente, 'Torta de Matrimonio estilo naked cake 3 pisos', '2026-12-28', Decimal('120000')),
            ]
            pedidos_data.extend(pedidos_extra)

            ped_count = 0
            pedidos_creados = []
            for i, (cliente, desc, fecha, precio) in enumerate(pedidos_data):
                estado = estados[i % len(estados)]
                p, created = Pedido.objects.get_or_create(
                    cliente=cliente,
                    descripcion=desc,
                    defaults={
                        'fecha_entrega': datetime.date.fromisoformat(fecha),
                        'precio_total': precio,
                        'estado': estado,
                        'diseno': f'Diseño artesanal {i+1}',
                    }
                )
                if created:
                    ped_count += 1
                    pedidos_creados.append(p)
            self.stdout.write(self.style.SUCCESS(f'  ✅ {ped_count} nuevos pedidos (total: {Pedido.objects.count()})'))

            # --- Despachos demo ---
            if pedidos_creados:
                despacho_data = [
                    ('Av. Las Condes 12543, Santiago', 'Ruta Oriente - Vitacura', 'pendiente'),
                    ('Calle Bellavista 234, Providencia', 'Ruta Norte - Providencia', 'en_ruta'),
                ]
                disp_count = 0
                for i, (pedido) in enumerate(pedidos_creados[:2]):
                    addr, ruta, estado = despacho_data[i % len(despacho_data)]
                    d, created = Despacho.objects.get_or_create(
                        pedido=pedido,
                        defaults={
                            'direccion': addr,
                            'ruta': ruta,
                            'estado': estado,
                        }
                    )
                    if created:
                        disp_count += 1
                self.stdout.write(self.style.SUCCESS(f'  ✅ {disp_count} nuevos despachos (total: {Despacho.objects.count()})'))

        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('🎉 Seed completado exitosamente!'))
        self.stdout.write('')
        self.stdout.write('  📋 Credenciales Demo:')
        self.stdout.write('     👤 Cliente → username: camilasoto | email: camila.soto@gmail.com | contraseña: 123456')
        self.stdout.write('     🔑 Admin   → username: admin       | contraseña: 123456')
