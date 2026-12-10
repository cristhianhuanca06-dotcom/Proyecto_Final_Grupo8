# pylint: disable=no-member,too-many-locals,too-many-branches
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.http import HttpResponseBadRequest
from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date, parse_datetime
from .forms import EdificioForm, LecturaForm, MedidorForm, UsuarioRegistroForm
from .models import Edificio, Lectura, Medidor, Usuario


ACCIONES_VALIDAS = {
    "crear_edificio",
    "crear_medidor",
    "crear_usuario",
    "crear_lectura",
    "eliminar_lectura",
}


def panel_control(request):
    form = None
    if request.method == "POST":
        accion = request.POST.get("accion")
        if accion not in ACCIONES_VALIDAS:
            return HttpResponseBadRequest("Acción no válida o ausente.")
        if accion == "crear_edificio":
            form = EdificioForm(request.POST)
            if form.is_valid():
                form.save()
                return redirect("panel_control")
        elif accion == "crear_medidor":
            form = MedidorForm(request.POST)
            if form.is_valid():
                form.save()
                return redirect("panel_control")
        elif accion == "crear_usuario":
            form = UsuarioRegistroForm(request.POST)
            if form.is_valid():
                form.save()
                return redirect("panel_control")
        elif accion == "crear_lectura":
            form = LecturaForm(request.POST)
            if form.is_valid():
                lectura = form.save(commit=False)
                if lectura.limite_m3 is None and lectura.medidor_id:
                    lectura.limite_m3 = lectura.medidor.limite_m3
                try:
                    lectura.save()
                    return redirect("panel_control")
                except ValidationError as exc:
                    for campo, mensajes in exc.message_dict.items():
                        for msg in mensajes:
                            form.add_error(campo if campo in form.fields else None, msg)
        elif accion == "eliminar_lectura":
            lectura = get_object_or_404(Lectura, pk=request.POST.get("lectura_id"))
    else:
        form = None

    edificio_id = request.GET.get("edificio", "").strip()
    mes = request.GET.get("mes", "").strip()  # formato YYYY-MM
    fecha_inicio = request.GET.get("fecha_inicio", "").strip()  # formato YYYY-MM-DD
    fecha_fin = request.GET.get("fecha_fin", "").strip()  # formato YYYY-MM-DD

    lecturas_qs = Lectura.objects.select_related("medidor", "medidor__edificio", "usuario").order_by(
        "-fecha", "-id"
    )

    if edificio_id.isdigit():
        lecturas_qs = lecturas_qs.filter(medidor__edificio_id=int(edificio_id))

    if mes and len(mes) == 7 and "-" in mes:
        anio_str, mes_str = mes.split("-", 1)
        if anio_str.isdigit() and mes_str.isdigit():
            lecturas_qs = lecturas_qs.filter(fecha__year=int(anio_str), fecha__month=int(mes_str))

    f_ini = parse_date(fecha_inicio) if fecha_inicio else None
    f_fin = parse_date(fecha_fin) if fecha_fin else None
    if f_ini:
        dt_ini = parse_datetime(f"{f_ini.isoformat()}T00:00:00")
        lecturas_qs = lecturas_qs.filter(fecha__gte=dt_ini)
    if f_fin:
        dt_fin = parse_datetime(f"{f_fin.isoformat()}T23:59:59.999999")
        lecturas_qs = lecturas_qs.filter(fecha__lte=dt_fin)

    lecturas_lista = list(lecturas_qs)
    for item in lecturas_lista:
        limite_ref = item.limite_m3 if item.limite_m3 is not None else item.medidor.limite_m3
        item.excede_limite = item.consumo_m3 > limite_ref
        item.limite_referencia = limite_ref

    total_consumo = sum((item.consumo_m3 for item in lecturas_lista), Decimal("0.00"))
    lecturas_excedidas = [item for item in lecturas_lista if item.excede_limite]

    reporte_edificio = (
        lecturas_qs.values("medidor__edificio__id", "medidor__edificio__nombre")
        .annotate(consumo_total=Sum("consumo_m3"))
        .order_by("medidor__edificio__nombre")
    )

    reporte_mensual = (
        lecturas_qs.annotate(mes_periodo=TruncMonth("fecha"))
        .values("mes_periodo")
        .annotate(consumo_total=Sum("consumo_m3"))
        .order_by("-mes_periodo")
    )

    contexto = {
        "edificio_form": form if isinstance(form, EdificioForm) else EdificioForm(),
        "medidor_form": form if isinstance(form, MedidorForm) else MedidorForm(),
        "lectura_form": form if isinstance(form, LecturaForm) else LecturaForm(),
        "usuario_form": form if isinstance(form, UsuarioRegistroForm) else UsuarioRegistroForm(),
        "edificios": Edificio.objects.all().order_by("nombre"),
        "medidores": Medidor.objects.select_related("edificio").order_by("codigo"),
        "usuarios": Usuario.objects.all().order_by("nombre"),
        "lecturas": lecturas_lista,
        "total_consumo": total_consumo,
        "lecturas_excedidas": lecturas_excedidas,
        "reporte_edificio": reporte_edificio,
        "reporte_mensual": reporte_mensual,
        "filtros": {
            "edificio": edificio_id,
            "mes": mes,
            "fecha_inicio": fecha_inicio,
            "fecha_fin": fecha_fin,
        },
    }
    return render(request, "control_agua/panel.html", contexto)