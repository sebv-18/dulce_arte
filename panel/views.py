import json
import logging

from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.contrib import messages
from django.db import transaction
from django.db.models import Sum
from django.http import JsonResponse
from django.utils.http import url_has_allowed_host_and_scheme

from .forms import RegistroClienteForm
from pedidos.models import Cliente, Pedido
from productos.models import Ingrediente
from despachos.models import Despacho

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _is_ajax(request):
    return (
        request.headers.get("x-requested-with") == "XMLHttpRequest"
        or request.content_type == "application/json"
        or "application/json" in request.headers.get("accept", "")
    )


def _get_data(request):
    """Devuelve los datos del POST, sea form-data o JSON."""
    if request.POST:
        return request.POST
    if request.body:
        try:
            data = json.loads(request.body)
            return data if isinstance(data, dict) else {}
        except (ValueError, UnicodeDecodeError):
            return {}
    return {}


def _safe_next(request, default):
    """Respeta ?next= solo si apunta a este mismo sitio."""
    next_url = request.POST.get("next") or request.GET.get("next") or ""
    if next_url and url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return next_url
    return default


# ---------------------------------------------------------------------------
# Serialización
# ---------------------------------------------------------------------------
def serialize_app_data(user, for_admin=False):
    """
    Serializa datos reales desde PostgreSQL hacia la estructura esperada por el frontend.
    """
    user_info = {
        "isLoggedIn": user.is_authenticated,
        "role": "admin" if (user.is_authenticated and user.is_staff) else "cliente",
        "name": (user.get_full_name() or user.username) if user.is_authenticated else "Invitado",
        "email": user.email if user.is_authenticated else "",
        "username": user.username if user.is_authenticated else "",
        "isStaff": user.is_authenticated and user.is_staff,
    }

    if user.is_authenticated and hasattr(user, "cliente") and user.cliente.nombre:
        user_info["name"] = user.cliente.nombre

    # Pedidos
    if for_admin and user.is_authenticated and user.is_staff:
        pedidos_qs = Pedido.objects.select_related("cliente", "despacho").all().order_by("-id")
    elif user.is_authenticated and hasattr(user, "cliente"):
        pedidos_qs = (
            Pedido.objects.filter(cliente=user.cliente)
            .select_related("cliente", "despacho")
            .order_by("-id")
        )
    else:
        pedidos_qs = Pedido.objects.none()

    orders_list = []
    for p in pedidos_qs:
        orders_list.append({
            "id": p.id,
            "code": f"DA-2026-{p.id}",
            "cliente": p.cliente.nombre if p.cliente else "Cliente General",
            "telefono": p.cliente.telefono if p.cliente else "",
            "descripcion": p.descripcion,
            "diseno": p.diseno or "",
            "fecha_entrega": p.fecha_entrega.isoformat() if p.fecha_entrega else "",
            "precio_total": float(p.precio_total),
            "estado": p.estado,
        })

    # Ingredientes
    ingredientes_qs = Ingrediente.objects.filter(activo=True).order_by("nombre")
    ingredients_list = [
        {
            "id": ing.id,
            "nombre": ing.nombre,
            "stock": float(ing.stock_actual),
            "minimo": float(ing.stock_minimo),
            "unidad": ing.unidad_medida,
        }
        for ing in ingredientes_qs
    ]

    # Despachos
    if for_admin and user.is_authenticated and user.is_staff:
        despachos_qs = (
            Despacho.objects.select_related("pedido", "pedido__cliente").all().order_by("-id")
        )
    elif user.is_authenticated and hasattr(user, "cliente"):
        despachos_qs = (
            Despacho.objects.filter(pedido__cliente=user.cliente)
            .select_related("pedido", "pedido__cliente")
            .order_by("-id")
        )
    else:
        despachos_qs = Despacho.objects.none()

    dispatches_list = []
    for d in despachos_qs:
        dispatches_list.append({
            "id": d.id,
            "pedido_id": d.pedido.id,
            "cliente": d.pedido.cliente.nombre if (d.pedido and d.pedido.cliente) else "Cliente",
            "direccion": d.direccion,
            "ruta": d.ruta or "Zona Metropolitana",
            "estado": d.estado,
            "firma": d.firma_receptor or "",
            "fecha_entrega": d.fecha_entrega.isoformat() if d.fecha_entrega else "",
        })

    return {
        "user": user_info,
        "orders": orders_list,
        "ingredients": ingredients_list,
        "dispatches": dispatches_list,
    }


# ---------------------------------------------------------------------------
# Autenticación
# ---------------------------------------------------------------------------
def registro(request):
    is_ajax = _is_ajax(request)

    if request.method == "POST":
        form = RegistroClienteForm(_get_data(request))
        if form.is_valid():
            with transaction.atomic():
                usuario = form.save()

                correo = form.cleaned_data["correo"].strip().lower()
                cliente = Cliente.objects.filter(
                    correo__iexact=correo, usuario__isnull=True
                ).first()
                if cliente:
                    cliente.usuario = usuario
                    cliente.nombre = form.cleaned_data["nombre"]
                    cliente.telefono = form.cleaned_data["telefono"]
                    cliente.save()
                else:
                    Cliente.objects.create(
                        usuario=usuario,
                        nombre=form.cleaned_data["nombre"],
                        telefono=form.cleaned_data["telefono"],
                        correo=correo,
                    )

            # Con varios backends hay que indicar cuál usar; con uno solo no estorba.
            login(request, usuario, backend="django.contrib.auth.backends.ModelBackend")

            if is_ajax:
                return JsonResponse({
                    "success": True,
                    "message": "¡Tu cuenta fue creada correctamente!",
                    "redirect": "/",
                })

            messages.success(request, "¡Tu cuenta fue creada correctamente!")
            return redirect("inicio")

        errors = {field: [str(e) for e in errs] for field, errs in form.errors.items()}
        if is_ajax:
            return JsonResponse({"success": False, "errors": errors}, status=400)
        return render(request, "panel/registro.html", {"form": form})

    if request.user.is_authenticated:
        return redirect("inicio")

    return render(request, "panel/registro.html", {"form": RegistroClienteForm()})


def iniciar_sesion(request):
    is_ajax = _is_ajax(request)

    if request.method == "POST":
        data = _get_data(request)

        identificador = (data.get("username") or data.get("email") or "").strip()
        password = data.get("password") or ""

        if not identificador or not password:
            error_msg = "Ingresa tu usuario (o correo) y tu contraseña."
            if is_ajax:
                return JsonResponse({"success": False, "error": error_msg}, status=400)
            return render(request, "panel/login.html", {"error": error_msg})

        # Buscar por username o por correo (sin distinguir mayúsculas)
        candidato = (
            User.objects.filter(username__iexact=identificador).first()
            or User.objects.filter(email__iexact=identificador).first()
        )
        username_real = candidato.username if candidato else identificador

        usuario = authenticate(request, username=username_real, password=password)

        if usuario is not None:
            login(request, usuario)
            destino = "/panel/" if usuario.is_staff else "/"
            redirect_url = _safe_next(request, destino)

            if is_ajax:
                return JsonResponse({
                    "success": True,
                    "is_staff": usuario.is_staff,
                    "redirect": redirect_url,
                    "username": usuario.username,
                    "name": usuario.get_full_name() or usuario.username,
                })
            return redirect(redirect_url)

        # --- Falló la autenticación: registrar el motivo real en la consola ---
        if candidato is None:
            logger.warning("Login fallido: no existe el usuario/correo '%s'", identificador)
            error_msg = "Usuario o contraseña incorrectos."
        elif not candidato.is_active:
            logger.warning("Login fallido: '%s' está inactivo (is_active=False)", candidato.username)
            error_msg = "Tu cuenta está desactivada. Contacta al administrador."
        else:
            logger.warning("Login fallido: contraseña incorrecta para '%s'", candidato.username)
            error_msg = "Usuario o contraseña incorrectos."

        if is_ajax:
            return JsonResponse({"success": False, "error": error_msg}, status=401)

        return render(request, "panel/login.html", {"error": error_msg})

    if request.user.is_authenticated:
        return redirect("/panel/" if request.user.is_staff else "/")

    return render(request, "panel/login.html")


def cerrar_sesion(request):
    if request.method == "POST":
        logout(request)
        if _is_ajax(request):
            return JsonResponse({"success": True, "redirect": "/"})
    return redirect("inicio")


def auth_me(request):
    """Endpoint informativo para obtener el estado actual de la sesión."""
    user = request.user
    if user.is_authenticated:
        name = user.get_full_name() or user.username
        if hasattr(user, "cliente") and user.cliente.nombre:
            name = user.cliente.nombre
        return JsonResponse({
            "isLoggedIn": True,
            "username": user.username,
            "email": user.email,
            "name": name,
            "isStaff": user.is_staff,
            "role": "admin" if user.is_staff else "cliente",
        })
    return JsonResponse({"isLoggedIn": False, "role": "cliente"})


# ---------------------------------------------------------------------------
# Vistas principales
# ---------------------------------------------------------------------------
def inicio(request):
    """Vista del Local / Cliente: catálogo, cotizador, rastreador y pedidos del cliente."""
    app_data = serialize_app_data(request.user, for_admin=False)

    contexto = {
        "app_data_json": json.dumps(app_data),
        "es_admin": request.user.is_authenticated and request.user.is_staff,
        "usuario": request.user,
    }
    return render(request, "index.html", contexto)


@login_required(login_url="login")
def admin_panel(request):
    """Vista Administrativa / Taller. Solo usuarios con is_staff."""
    if not request.user.is_staff:
        raise PermissionDenied(
            "Acceso restringido: se requieren permisos administrativos para ingresar al Taller."
        )

    app_data = serialize_app_data(request.user, for_admin=True)

    ventas_totales = Pedido.objects.aggregate(total=Sum("precio_total"))["total"] or 0

    contexto = {
        "app_data_json": json.dumps(app_data),
        "es_admin": True,
        "usuario": request.user,
        "total_clientes": Cliente.objects.count(),
        "total_pedidos": Pedido.objects.count(),
        "total_ingredientes": Ingrediente.objects.count(),
        "total_despachos": Despacho.objects.count(),
        "ventas_totales": ventas_totales,
        "ultimos_pedidos": Pedido.objects.select_related("cliente").order_by("-fecha_creacion")[:10],
    }
    return render(request, "panel/inicio.html", contexto)