from dataclasses import dataclass

from apps.accounts.models import Role
from apps.accounts.policies import AccessPolicy


@dataclass(frozen=True)
class MenuItem:
    """Opción del menú principal y los roles que pueden verla."""

    key: str
    label: str
    description: str
    path: str
    icon: str
    roles: tuple

    def to_dict(self):
        """Representa la opción para la respuesta de la API."""
        return {
            "key": self.key,
            "label": self.label,
            "description": self.description,
            "path": self.path,
            "icon": self.icon,
        }


class RoleMenuBuilder:
    """Construye el menú principal según el rol de la persona."""

    ITEMS = (
        MenuItem(
            key="dashboard",
            label="Inicio",
            description="Resumen de tu cuenta y accesos rápidos.",
            path="/dashboard/",
            icon="home",
            roles=AccessPolicy.ALL_ROLES,
        ),
        MenuItem(
            key="tickets",
            label="Tickets",
            description="Crea tus tickets y sigue su avance.",
            path="/tickets/",
            icon="ticket",
            roles=(Role.USER,),
        ),
        MenuItem(
            key="tickets",
            label="Tickets",
            description="Atiende los tickets que tienes asignados.",
            path="/tickets/",
            icon="ticket",
            roles=(Role.TECHNICIAN,),
        ),
        MenuItem(
            key="tickets",
            label="Tickets",
            description="Asigna los tickets y ciérralos cuando estén resueltos.",
            path="/tickets/",
            icon="ticket",
            roles=(Role.SUPERVISOR,),
        ),
        MenuItem(
            key="categories",
            label="Categorías",
            description="Consulta las categorías de las solicitudes.",
            path="/categories/",
            icon="tag",
            roles=(Role.USER,),
        ),
        MenuItem(
            key="categories",
            label="Categorías",
            description="Crea y actualiza las categorías de las solicitudes.",
            path="/categories/",
            icon="tag",
            roles=(Role.TECHNICIAN, Role.SUPERVISOR),
        ),
        MenuItem(
            key="priorities",
            label="Prioridades",
            description="Consulta las prioridades de las solicitudes.",
            path="/priorities/",
            icon="flag",
            roles=(Role.USER,),
        ),
        MenuItem(
            key="priorities",
            label="Prioridades",
            description="Crea y actualiza las prioridades de las solicitudes.",
            path="/priorities/",
            icon="flag",
            roles=(Role.TECHNICIAN, Role.SUPERVISOR),
        ),
        MenuItem(
            key="users",
            label="Usuarios",
            description="Administra las cuentas y los roles del equipo.",
            path="/users/",
            icon="users",
            roles=AccessPolicy.USER_MANAGE,
        ),
    )

    def __init__(self, user):
        self.role = user.role

    def items(self):
        """Devuelve las opciones visibles para el rol de la persona."""
        return [item for item in self.ITEMS if self.role in item.roles]

    def build(self):
        """Devuelve el menú completo con el rol de la persona."""
        return {
            "role": self.role,
            "role_label": self.role.label if self.role else "",
            "items": [item.to_dict() for item in self.items()],
        }
