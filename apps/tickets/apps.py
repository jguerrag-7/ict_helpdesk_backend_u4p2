from django.apps import AppConfig


class TicketsConfig(AppConfig):
    """Configuración del módulo de tickets."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.tickets"
    label = "tickets"
    verbose_name = "Tickets"
