from django.contrib import admin
from django.utils.html import format_html
from .models import Cliente, Pedido, DetallePedido, Cotizacion


class DetallePedidoInline(admin.TabularInline):
    model = DetallePedido
    extra = 1
    autocomplete_fields = ['ingrediente']


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'telefono', 'correo', 'usuario_link')
    search_fields = ('nombre', 'telefono', 'correo', 'usuario__username')

    @admin.display(description="Usuario Django")
    def usuario_link(self, obj):
        if obj.usuario:
            return format_html('<strong>{}</strong> ({})', obj.usuario.username, "Staff" if obj.usuario.is_staff else "Cliente")
        return format_html('<span style="color: #9CA3AF;">Sin cuenta vinculada</span>')


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ('id', 'cliente', 'estado_badge', 'precio_total', 'fecha_entrega', 'fecha_creacion')
    search_fields = ('id', 'cliente__nombre', 'descripcion', 'diseno')
    list_filter = ('estado', 'fecha_entrega', 'fecha_creacion')
    inlines = [DetallePedidoInline]

    @admin.display(description="Estado de Cocina (Kanban)")
    def estado_badge(self, obj):
        colors = {
            'RECIBIDO': '#B45309; background-color: #FEF3C7',
            'PREPARACION': '#7C3AED; background-color: #EDE9FE',
            'HORNEADO': '#C2410C; background-color: #FFEDD5',
            'CALIDAD': '#0369A1; background-color: #E0F2FE',
            'LISTO': '#047857; background-color: #D1FAE5',
        }
        style = colors.get(obj.estado, '#374151; background-color: #F3F4F6')
        return format_html(
            '<span style="color: {}; padding: 3px 10px; border-radius: 9999px; font-weight: bold; font-size: 11px;">{}</span>',
            style,
            obj.get_estado_display()
        )


@admin.register(DetallePedido)
class DetallePedidoAdmin(admin.ModelAdmin):
    list_display = ('id', 'pedido', 'ingrediente', 'cantidad')
    search_fields = ('pedido__id', 'ingrediente__nombre')
    list_filter = ('ingrediente',)


@admin.register(Cotizacion)
class CotizacionAdmin(admin.ModelAdmin):
    list_display = ('id', 'cliente', 'precio_estimado', 'aceptada_badge', 'fecha_entrega_solicitada', 'fecha_creacion')
    search_fields = ('cliente__nombre', 'descripcion')
    list_filter = ('aceptada', 'fecha_creacion')

    @admin.display(description="Estado Cotización")
    def aceptada_badge(self, obj):
        if obj.aceptada:
            return format_html('<span style="color: #047857; background-color: #D1FAE5; padding: 3px 10px; border-radius: 9999px; font-weight: bold; font-size: 11px;">Aceptada</span>')
        return format_html('<span style="color: #6B7280; background-color: #F3F4F6; padding: 3px 10px; border-radius: 9999px; font-weight: bold; font-size: 11px;">Pendiente</span>')
