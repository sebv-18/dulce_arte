from django.contrib import admin
from django.utils.html import format_html
from .models import Ingrediente


@admin.register(Ingrediente)
class IngredienteAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'unidad_medida', 'stock_actual', 'stock_minimo', 'estado_stock', 'activo')
    search_fields = ('nombre',)
    list_filter = ('activo', 'unidad_medida')

    @admin.display(description="Nivel de Stock (BOM)")
    def estado_stock(self, obj):
        if obj.stock_actual <= obj.stock_minimo:
            return format_html(
                '<span style="color: #991B1B; background-color: #FEE2E2; padding: 3px 10px; border-radius: 9999px; font-weight: bold; font-size: 11px;">⚠️ Stock Crítico ({})</span>',
                obj.stock_actual
            )
        return format_html(
            '<span style="color: #065F46; background-color: #D1FAE5; padding: 3px 10px; border-radius: 9999px; font-weight: bold; font-size: 11px;">✓ Óptimo</span>'
        )
