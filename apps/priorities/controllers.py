from rest_framework import viewsets

from apps.accounts.models import Role
from apps.accounts.policies import AccessPolicy
from apps.core.mixins import ActiveRecordsForRolesMixin, AuditTrailMixin, RolePermissionMixin
from apps.priorities.models import Priority
from apps.priorities.serializers import PrioritySerializer


class PriorityViewSet(RolePermissionMixin, AuditTrailMixin, ActiveRecordsForRolesMixin, viewsets.ModelViewSet):
    """Crea, consulta, actualiza y elimina las prioridades de las solicitudes."""

    queryset = Priority.objects.select_related("created_by", "updated_by")
    serializer_class = PrioritySerializer
    role_permissions = {
        "list": AccessPolicy.PRIORITY_READ,
        "retrieve": AccessPolicy.PRIORITY_READ,
        "create": AccessPolicy.PRIORITY_WRITE,
        "update": AccessPolicy.PRIORITY_WRITE,
        "partial_update": AccessPolicy.PRIORITY_WRITE,
        "destroy": AccessPolicy.PRIORITY_DELETE,
    }
    active_only_roles = (Role.USER,)
    search_fields = ("name", "description")
    ordering_fields = ("id", "name", "created_at", "updated_at")
    ordering = ("id",)

    def get_queryset(self):
        queryset = super().get_queryset()
        is_active = self.request.query_params.get("is_active")
        if is_active in ("true", "false"):
            queryset = queryset.filter(is_active=is_active == "true")
        return queryset
