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