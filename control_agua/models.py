# pylint: disable=no-member,too-many-ancestors,invalid-str-returned
from decimal import Decimal
import bcrypt
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.db.models import UniqueConstraint


class Edificio(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    direccion = models.CharField(max_length=150)
    zona = models.CharField(max_length=50)

    class Meta:
        db_table = "edificios"
        indexes = [
            models.Index(fields=["nombre"], name="idx_edificios_nombre"),
        ]

    def __str__(self):
        return self.nombre


class Medidor(models.Model):
    edificio = models.ForeignKey(
        Edificio,
        on_delete=models.CASCADE,
        related_name="medidores",
        db_column="edificio_id",
    )
    codigo = models.CharField(max_length=50, unique=True)
    marca = models.CharField(max_length=50)
    ubicacion = models.CharField(max_length=100)
    fecha_instalacion = models.DateField()
    limite_m3 = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        db_table = "medidores"
        indexes = [
            models.Index(fields=["edificio"], name="idx_medidores_edificio"),
        ]

    def __str__(self):
        return f"{self.codigo} ({self.edificio.nombre})"


class Usuario(models.Model):
    ROL_ADMIN = "admin"
    ROL_LECTOR = "lector"
    ROLES = [
        (ROL_ADMIN, "admin"),
        (ROL_LECTOR, "lector"),
    ]

    nombre = models.CharField(max_length=100, unique=True)
    password_hash = models.CharField(max_length=255)
    rol = models.CharField(max_length=10, choices=ROLES, default=ROL_LECTOR)

    class Meta:
        db_table = "usuarios"

    def set_password(self, raw_password: str):
        salt = bcrypt.gensalt()
        self.password_hash = bcrypt.hashpw(raw_password.encode("utf-8"), salt).decode("utf-8")

    def check_password(self, raw_password: str) -> bool:
        if not self.password_hash:
            return False
        return bcrypt.checkpw(raw_password.encode("utf-8"), self.password_hash.encode("utf-8"))

    def __str__(self):
        return f"{self.nombre} ({self.rol})"


class Lectura(models.Model):
    medidor = models.ForeignKey(
        Medidor,
        on_delete=models.CASCADE,
        related_name="lecturas",
        db_column="medidor_id",
    )
    usuario = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        related_name="lecturas",
        db_column="usuario_id",
    )
    fecha = models.DateTimeField()
    acumulado_m3 = models.DecimalField(max_digits=12, decimal_places=2)
    limite_m3 = models.DecimalField(max_digits=12, decimal_places=2, blank=True)
    consumo_m3 = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))

    class Meta:
        db_table = "lecturas"
        ordering = ["fecha", "id"]
        constraints = [
            UniqueConstraint(fields=["medidor", "fecha"], name="uq_lecturas_medidor_fecha"),
        ]
        indexes = [
            models.Index(fields=["medidor"], name="idx_lecturas_medidor"),
            models.Index(fields=["fecha"], name="idx_lecturas_fecha"),
            models.Index(fields=["usuario"], name="idx_lecturas_usuario"),
        ]

    def _lectura_anterior(self):
        qs = Lectura.objects.filter(medidor=self.medidor)
        if self.pk:
            qs = qs.exclude(pk=self.pk)
        return qs.filter(fecha__lt=self.fecha).order_by("-fecha", "-id").first()

    def _lectura_siguiente(self):
        qs = Lectura.objects.filter(medidor=self.medidor)
        if self.pk:
            qs = qs.exclude(pk=self.pk)
        return qs.filter(fecha__gt=self.fecha).order_by("fecha", "id").first()

    def clean(self):
        if self.acumulado_m3 is None or self.acumulado_m3 < Decimal("0.00"):
            raise ValidationError({"acumulado_m3": "El acumulado en m3 debe ser mayor o igual a 0."})

        if self.limite_m3 is None and self.medidor_id:
            self.limite_m3 = self.medidor.limite_m3

        anterior = self._lectura_anterior()
        if anterior and self.acumulado_m3 < anterior.acumulado_m3:
            raise ValidationError({
                "acumulado_m3": (
                    f"El acumulado ({self.acumulado_m3}) no puede ser menor que la lectura "
                    f"anterior ({anterior.acumulado_m3})."
                )
            })

        siguiente = self._lectura_siguiente()
        if siguiente and self.acumulado_m3 > siguiente.acumulado_m3:
            raise ValidationError({
                "acumulado_m3": (
                    f"El acumulado ({self.acumulado_m3}) no puede superar una lectura "
                    f"posterior ya registrada ({siguiente.acumulado_m3})."
                )
            })

        self.consumo_m3 = (
            self.acumulado_m3 - anterior.acumulado_m3
            if anterior
            else self.acumulado_m3
        )

    @classmethod
    def _recalcular_posteriores(cls, medidor_id: int, desde_fecha):
        lecturas = list(
            cls.objects.filter(medidor_id=medidor_id, fecha__gt=desde_fecha).order_by("fecha", "id")
        )
        prev = (
            cls.objects.filter(medidor_id=medidor_id, fecha__lte=desde_fecha)
            .order_by("-fecha", "-id")
            .first()
        )
        prev_acum = prev.acumulado_m3 if prev else Decimal("0.00")

        for item in lecturas:
            if item.acumulado_m3 < prev_acum:
                raise ValidationError(
                    f"Inconsistencia en lectura posterior #{item.pk}: acumulado {item.acumulado_m3} "
                    f"menor que {prev_acum}."
                )
            item.consumo_m3 = item.acumulado_m3 - prev_acum
            prev_acum = item.acumulado_m3

        if lecturas:
            cls.objects.bulk_update(lecturas, ["consumo_m3"])

    def save(self, *args, **kwargs):
        with transaction.atomic():
            self.full_clean()
            super().save(*args, **kwargs)
            Lectura._recalcular_posteriores(self.medidor_id, self.fecha)

    def delete(self, *args, **kwargs):
        with transaction.atomic():
            medidor_id = self.medidor_id
            fecha_borrada = self.fecha
            super().delete(*args, **kwargs)
            Lectura._recalcular_posteriores(medidor_id, fecha_borrada)

    def __str__(self):
        return f"{self.medidor.codigo} | {self.fecha:%Y-%m-%d %H:%M} | {self.consumo_m3} m3"