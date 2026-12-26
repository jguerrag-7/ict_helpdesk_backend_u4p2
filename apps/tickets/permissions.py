from rest_framework.permissions import BasePermission

from apps.tickets.policies import TicketPolicy


class HasTicketAccess(BasePermission):
    """Permite el acceso a un ticket solo a su solicitante, a su técnico asignado o a un supervisor."""

    message = "No tienes acceso a este ticket."

    def has_object_permission(self, request, view, obj):
        return TicketPolicy(request.user).can_access(obj)
