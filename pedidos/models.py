from django.db import models
from django.contrib.auth.models import User
from productos.models import Ingrediente



class Cliente(models.Model):
    usuario = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='cliente'
    )
    nombre = models.CharField(max_length=120)
    telefono = models.CharField(max_length=20)
    correo = models.EmailField(blank=True)

    def __str__(self):
        return self.nombre



class Pedido(models.Model):

    ESTADOS = [
        ('RECIBIDO', 'Recibido'),
        ('PREPARACION', 'En Preparación'),
        ('HORNEADO', 'Horneado/Decorado'),
        ('CALIDAD', 'Control de Calidad'),
        ('LISTO', 'Listo'),
    ]

    cliente = models.ForeignKey(
        Cliente, on_delete=models.PROTECT, related_name='pedidos'
    )
    descripcion = models.TextField()
    diseno = models.TextField(blank=True)
    fecha_entrega = models.DateTimeField()
    precio_total = models.DecimalField(max_digits=10, decimal_places=2)
    estado = models.CharField(max_length=20, choices=ESTADOS, default='RECIBIDO')
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Pedido #{self.id} - {self.cliente.nombre}"


class DetallePedido(models.Model):
    pedido = models.ForeignKey(
        Pedido, on_delete=models.CASCADE, related_name='detalles'
    )
    ingrediente = models.ForeignKey(
        Ingrediente, on_delete=models.PROTECT
    )
    cantidad = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.ingrediente.nombre} - {self.cantidad}"


class Cotizacion(models.Model):
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT)
    descripcion = models.TextField()
    diseno = models.TextField(blank=True)
    fecha_entrega_solicitada = models.DateTimeField()
    precio_estimado = models.DecimalField(max_digits=10, decimal_places=2)
    aceptada = models.BooleanField(default=False)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Cotización #{self.id} - {self.cliente.nombre}"
