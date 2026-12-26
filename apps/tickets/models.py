from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.accounts.models import Role
from apps.core.models import TimeStampedModelMixin


class TicketStatus(models.TextChoices):
    """Estados del ticket, en el orden en que se recorren."""

    OPEN = "open", "Abierto"
    IN_PROGRESS = "in_progress", "En proceso"
    RESOLVED = "resolved", "Resuelto"
    CLOSED = "closed", "Cerrado"

    @property
    def next(self):
        """Estado que sigue en el flujo, o None si es el último."""
        flow = list(TicketStatus)
        position = flow.index(self) + 1
        return flow[position] if position < len(flow) else None


class TicketQuerySet(models.QuerySet):
    """Consultas de tickets según el rol de la persona."""

    def visible_to(self, user):
        """Limita a los tickets propios, a los asignados o a todos, según el rol."""
        role = user.role
        if role == Role.SUPERVISOR:
            return self
        if role == Role.TECHNICIAN:
            return self.filter(assigned_to=user)
        if role == Role.USER:
            return self.filter(requester=user)
        return self.none()


class Ticket(TimeStampedModelMixin):
    """Solicitud de soporte técnico que reporta una persona."""

    title = models.CharField("título", max_length=120)
    description = models.TextField("descripción", max_length=2000)
    category = models.ForeignKey(
        "categories.Category", verbose_name="categoría", on_delete=models.PROTECT, related_name="tickets"
    )
    priority = models.ForeignKey(
        "priorities.Priority", verbose_name="prioridad", on_delete=models.PROTECT, related_name="tickets"
    )
    status = models.CharField(
        "estado", max_length=20, choices=TicketStatus.choices, default=TicketStatus.OPEN, db_index=True
    )
    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="solicitante",
        on_delete=models.PROTECT,
        related_name="requested_tickets",
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="técnico asignado",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="assigned_tickets",
    )
    resolved_at = models.DateTimeField("fecha de resolución", null=True, blank=True)
    closed_at = models.DateTimeField("fecha de cierre", null=True, blank=True)

    objects = TicketQuerySet.as_manager()

    class Meta:
        verbose_name = "ticket"
        verbose_name_plural = "tickets"
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"#{self.pk} {self.title}"

    def set_status(self, status):
        """Cambia el estado y registra la fecha de resolución o de cierre."""
        self.status = status
        if status == TicketStatus.RESOLVED:
            self.resolved_at = timezone.now()
        elif status == TicketStatus.CLOSED:
            self.closed_at = timezone.now()


class Comment(TimeStampedModelMixin):
    """Comentario de seguimiento en un ticket."""

    ticket = models.ForeignKey(Ticket, verbose_name="ticket", on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="autor", on_delete=models.PROTECT, related_name="ticket_comments"
    )
    body = models.TextField("comentario", max_length=1000)

    class Meta:
        verbose_name = "comentario"
        verbose_name_plural = "comentarios"
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"Comentario {self.pk} del ticket #{self.ticket_id}"
