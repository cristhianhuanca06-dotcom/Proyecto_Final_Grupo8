from datetime import date, datetime, timezone as tz
from decimal import Decimal as D
from django.contrib import admin as dj_admin
from django.db.models import ProtectedError
from django.test import TestCase
from .admin import LecturaAdmin
from .models import Edificio, Lectura, Medidor, Usuario


def fecha(mes):
    return datetime(2026, mes, 10, 12, tzinfo=tz.utc)


class BaseTestCase(TestCase):
    def setUp(self):
        self.edificio = Edificio.objects.create(nombre="A", direccion="x", zona="z")
        self.medidor = Medidor.objects.create(
            edificio=self.edificio, codigo="M1", marca="m", ubicacion="u",
            fecha_instalacion=date(2020, 1, 1), limite_m3=D("15"),
        )
        self.usuario = Usuario(nombre="u", rol="lector")
        self.usuario.set_password("secreto")
        self.usuario.save()

    def crear_lectura(self, mes, acumulado):
        lectura = Lectura(
            medidor=self.medidor, usuario=self.usuario,
            fecha=fecha(mes), acumulado_m3=D(acumulado),
        )
        lectura.save()
        return lectura

    def consumos(self):
        return [item.consumo_m3 for item in Lectura.objects.order_by("fecha")]


class PanelPostInvalidoTests(BaseTestCase):
    def test_post_con_accion_desconocida_da_400(self):
        self.assertEqual(self.client.post("/", {"accion": "xxx"}).status_code, 400)

    def test_post_con_body_vacio_da_400(self):
        self.assertEqual(self.client.post("/", {}).status_code, 400)

    def test_post_valido_sigue_funcionando(self):
        resp = self.client.post("/", {
            "accion": "crear_edificio", "nombre": "B", "direccion": "y", "zona": "z",
        })
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(Edificio.objects.filter(nombre="B").exists())

    def test_get_sigue_funcionando(self):
        self.assertEqual(self.client.get("/").status_code, 200)

class AdminBorradoMasivoTests(BaseTestCase):
    def test_borrado_masivo_recalcula_consumos(self):
        self.crear_lectura(1, 10)
        self.crear_lectura(2, 30)
        self.crear_lectura(3, 50)
        modelo_admin = LecturaAdmin(Lectura, dj_admin.site)
        modelo_admin.delete_queryset(None, Lectura.objects.filter(fecha=fecha(2)))
        self.assertEqual(self.consumos(), [D("10"), D("40")])

    def test_borrado_masivo_de_varias_lecturas(self):
        for mes, acum in [(1, 10), (2, 30), (3, 50), (4, 70)]:
            self.crear_lectura(mes, acum)
        modelo_admin = LecturaAdmin(Lectura, dj_admin.site)
        modelo_admin.delete_queryset(None, Lectura.objects.filter(fecha__in=[fecha(2), fecha(3)]))
        self.assertEqual(self.consumos(), [D("10"), D("60")])

class ProteccionUsuarioTests(BaseTestCase):
    def test_no_se_borra_usuario_con_lecturas(self):
        self.crear_lectura(1, 10)
        with self.assertRaises(ProtectedError):
            self.usuario.delete()
        self.assertEqual(Lectura.objects.count(), 1)

    def test_si_se_borra_usuario_sin_lecturas(self):
        self.usuario.delete()
        self.assertFalse(Usuario.objects.filter(pk=self.usuario.pk).exists())