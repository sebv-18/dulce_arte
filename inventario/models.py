
from django.db import models
from productos.models import Ingrediente
from pedidos.models import Pedido


class MovimientoInventario(models.Model):

    TIPOS = [
        ('ENTRADA', 'Entrada'),
        ('SALIDA', 'Salida'),
    ]

    ingrediente = models.ForeignKey(
        Ingrediente, on_delete=models.PROTECT,
        related_name='movimientos'
    )
    pedido = models.ForeignKey(
        Pedido, on_delete=models.SET_NULL,
        null=True, blank=True
    )
    tipo = models.CharField(max_length=10, choices=TIPOS)
    cantidad = models.DecimalField(max_digits=10, decimal_places=2)
    motivo = models.CharField(max_length=200)
    fecha = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.tipo} - {self.ingrediente.nombre}"
