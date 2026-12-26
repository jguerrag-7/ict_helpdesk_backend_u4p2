from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from apps.accounts.models import Role, User
from apps.categories.models import Category
from apps.priorities.models import Priority
from apps.tickets.models import Comment, Ticket, TicketStatus
from apps.tickets.policies import TicketPolicy


class PersonSerializer(serializers.ModelSerializer):
    """Identificación básica de una persona."""

    name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("id", "name")
        read_only_fields = fields

    def get_name(self, user):
        return user.full_name or user.username


class TicketCategorySerializer(serializers.ModelSerializer):
    """Categoría resumida de un ticket."""

    class Meta:
        model = Category
        fields = ("id", "name")
        read_only_fields = fields


class TicketPrioritySerializer(serializers.ModelSerializer):
    """Prioridad resumida de un ticket."""

    class Meta:
        model = Priority
        fields = ("id", "name")
        read_only_fields = fields


class TicketSerializer(serializers.ModelSerializer):
    """Datos de un ticket."""

    category = TicketCategorySerializer(read_only=True)
    priority = TicketPrioritySerializer(read_only=True)
    requester = PersonSerializer(read_only=True)
    assigned_to = PersonSerializer(read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    next_status = serializers.SerializerMethodField()

    class Meta:
        model = Ticket
        fields = (
            "id",
            "title",
            "description",
            "category",
            "priority",
            "status",
            "status_label",
            "next_status",
            "requester",
            "assigned_to",
            "created_at",
            "updated_at",
            "resolved_at",
            "closed_at",
        )
        read_only_fields = fields

    def get_next_status(self, ticket):
        return self.context["policy"].next_status(ticket)


class TicketCreateSerializer(serializers.ModelSerializer):
    """Datos con los que una persona reporta un ticket."""

    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.filter(is_active=True),
        error_messages={
            "required": "Elige una categoría.",
            "null": "Elige una categoría.",
            "does_not_exist": "Elige una categoría activa.",
            "incorrect_type": "Elige una categoría activa.",
        },
    )
    priority = serializers.PrimaryKeyRelatedField(
        queryset=Priority.objects.filter(is_active=True),
        error_messages={
            "required": "Elige una prioridad.",
            "null": "Elige una prioridad.",
            "does_not_exist": "Elige una prioridad activa.",
            "incorrect_type": "Elige una prioridad activa.",
        },
    )

    class Meta:
        model = Ticket
        fields = ("title", "description", "category", "priority")
        extra_kwargs = {
            "title": {
                "error_messages": {
                    "blank": "Escribe el título del ticket.",
                    "required": "Escribe el título del ticket.",
                    "max_length": "El título puede tener hasta 120 caracteres.",
                }
            },
            "description": {
                "error_messages": {
                    "blank": "Describe el problema.",
                    "required": "Describe el problema.",
                    "max_length": "La descripción puede tener hasta 2000 caracteres.",
                }
            },
        }

    def validate_title(self, value):
        title = " ".join(value.split())
        if len(title) < 5:
            raise serializers.ValidationError("El título debe tener al menos 5 caracteres.")
        return title

    def to_representation(self, instance):
        return TicketSerializer(instance, context=self.context).data


class TicketUpdateSerializer(serializers.ModelSerializer):
    """Asigna el ticket o lo pasa al siguiente estado del flujo."""

    assigned_to = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.with_effective_role().filter(effective_role=Role.TECHNICIAN, is_active=True),
        required=False,
        error_messages={
            "null": "Elige un técnico activo.",
            "does_not_exist": "Elige un técnico activo.",
            "incorrect_type": "Elige un técnico activo.",
        },
    )

    class Meta:
        model = Ticket
        fields = ("status", "assigned_to")

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError({"detail": "Indica el nuevo estado o el técnico asignado."})
        policy = self.context["policy"]
        if "assigned_to" in attrs:
            self.check_assignment(policy)
        if "status" in attrs:
            self.check_transition(policy, TicketStatus(attrs["status"]))
        return attrs

    def check_assignment(self, policy):
        """Verifica que la persona pueda asignar y que el ticket todavía lo admita."""
        if not policy.can_assign():
            raise PermissionDenied("Solo un supervisor puede asignar tickets.")
        if self.instance.status not in TicketPolicy.ASSIGNABLE_STATUSES:
            raise serializers.ValidationError(
                {"assigned_to": "Solo se puede asignar un ticket abierto o en proceso."}
            )

    def check_transition(self, policy, status):
        """Verifica que el cambio siga el flujo y que el rol de la persona lo permita."""
        current = TicketStatus(self.instance.status)
        if current.next is None:
            raise serializers.ValidationError({"status": "El ticket está cerrado y ya no cambia de estado."})
        if status != current.next:
            raise serializers.ValidationError(
                {"status": f"Un ticket en estado «{current.label}» solo puede pasar a «{current.next.label}»."}
            )
        if not policy.can_set_status(status):
            role = TicketPolicy.STATUS_ROLES[status].label.lower()
            raise PermissionDenied(f"Solo el rol {role} puede pasar el ticket a «{status.label}».")

    def update(self, instance, validated_data):
        if "assigned_to" in validated_data:
            instance.assigned_to = validated_data["assigned_to"]
        if "status" in validated_data:
            instance.set_status(validated_data["status"])
        instance.save()
        return instance

    def to_representation(self, instance):
        return TicketSerializer(instance, context=self.context).data


class CommentSerializer(serializers.ModelSerializer):
    """Comentario de un ticket."""

    author = PersonSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = ("id", "author", "body", "created_at")
        read_only_fields = ("id", "author", "created_at")
        extra_kwargs = {
            "body": {
                "error_messages": {
                    "blank": "Escribe el comentario.",
                    "required": "Escribe el comentario.",
                    "max_length": "El comentario puede tener hasta 1000 caracteres.",
                }
            }
        }

    def validate(self, attrs):
        if self.context["ticket"].status == TicketStatus.CLOSED:
            raise serializers.ValidationError({"detail": "El ticket está cerrado y ya no admite comentarios."})
        return attrs
