from django.db import models
from accounts.models import User


class OperacionExterna(models.Model):
    folio = models.CharField(max_length=40, unique=True)
    producto = models.ForeignKey('catalog.Product', on_delete=models.PROTECT, related_name='operaciones_externas')
    tipo = models.CharField(max_length=20, choices=[('reserva', 'Reserva/Descuento'), ('reposicion', 'Reposición/Ingreso')])
    cantidad = models.PositiveIntegerField()
    sistema_origen = models.CharField(max_length=60)
    referencia_externa = models.CharField(max_length=80, blank=True, default='')
    stock_anterior = models.IntegerField()
    stock_actual = models.IntegerField()
    creado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Operación Externa'
        verbose_name_plural = 'Operaciones Externas'
        ordering = ['-created_at']

    def __str__(self):
        return f"Folio {self.folio} - {self.producto.name}"