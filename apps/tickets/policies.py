from apps.accounts.models import Role
from apps.accounts.policies import AccessPolicy
from apps.tickets.models import TicketStatus


class TicketPolicy:
    """Define qué puede hacer una persona con un ticket concreto."""

    STATUS_ROLES = {
        TicketStatus.IN_PROGRESS: Role.TECHNICIAN,
        TicketStatus.RESOLVED: Role.TECHNICIAN,
        TicketStatus.CLOSED: Role.SUPERVISOR,
    }
    ASSIGNABLE_STATUSES = (TicketStatus.OPEN, TicketStatus.IN_PROGRESS)

    def __init__(self, user):
        self.user = user
        self.role = user.role

    def can_access(self, ticket):
        """Indica si la persona puede ver el ticket y participar en él."""
        if self.role == Role.SUPERVISOR:
            return True
        if self.role == Role.TECHNICIAN:
            return ticket.assigned_to_id == self.user.pk
        return self.role == Role.USER and ticket.requester_id == self.user.pk

    def can_assign(self):
        """Indica si la persona puede asignar tickets."""
        return self.role in AccessPolicy.TICKET_ASSIGN

    def can_set_status(self, status):
        """Indica si el rol de la persona puede pasar un ticket al estado recibido."""
        return self.STATUS_ROLES.get(status) == self.role

    def next_status(self, ticket):
        """Devuelve el estado al que la persona puede pasar el ticket, o None."""
        status = TicketStatus(ticket.status).next
        return status if status and self.can_access(ticket) and self.can_set_status(status) else None
