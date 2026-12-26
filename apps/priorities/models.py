from django.db import models
from django.db.models.functions import Lower

from apps.core.models import AuditModelMixin, TimeStampedModelMixin


class Priority(TimeStampedModelMixin, AuditModelMixin):
    """Prioridad con la que se atienden las solicitudes de soporte técnico."""

    name = models.CharField("nombre", max_length=80)
    description = models.TextField("descripción", max_length=500, blank=True)
    is_active = models.BooleanField("activa", default=True)

    class Meta:
        verbose_name = "prioridad"
        verbose_name_plural = "prioridades"
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                name="unique_priority_name_case_insensitive",
                violation_error_message="Ya existe una prioridad con ese nombre.",
            )
        ]

    def __str__(self):
        return self.name
