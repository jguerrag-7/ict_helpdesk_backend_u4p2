from django.apps import AppConfig


class PrioritiesConfig(AppConfig):
    """Configuración del módulo de prioridades de solicitudes."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.priorities"
    label = "priorities"
    verbose_name = "Prioridades"
