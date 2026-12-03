
from django.contrib import admin
from .models import MovimientoInventario


@admin.register(MovimientoInventario)
class MovimientoInventarioAdmin(admin.ModelAdmin):
    list_display = ('ingrediente', 'tipo', 'cantidad', 'pedido', 'fecha')
    search_fields = ('ingrediente__nombre', 'motivo')
    list_filter = ('tipo', 'fecha')
