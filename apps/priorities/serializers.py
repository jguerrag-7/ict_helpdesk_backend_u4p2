from rest_framework import serializers

from apps.priorities.models import Priority


class PrioritySerializer(serializers.ModelSerializer):
    """Datos de una prioridad de solicitudes."""

    created_by_name = serializers.SerializerMethodField()
    updated_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Priority
        fields = (
            "id",
            "name",
            "description",
            "is_active",
            "created_at",
            "updated_at",
            "created_by_name",
            "updated_by_name",
        )
        read_only_fields = ("id", "created_at", "updated_at", "created_by_name", "updated_by_name")
        extra_kwargs = {
            "name": {
                "error_messages": {
                    "blank": "Escribe el nombre de la prioridad.",
                    "required": "Escribe el nombre de la prioridad.",
                    "max_length": "El nombre puede tener hasta 80 caracteres.",
                }
            },
            "description": {"error_messages": {"max_length": "La descripción puede tener hasta 500 caracteres."}},
        }

    def get_created_by_name(self, priority):
        return str(priority.created_by) if priority.created_by else None

    def get_updated_by_name(self, priority):
        return str(priority.updated_by) if priority.updated_by else None

    def validate_name(self, value):
        name = " ".join(value.split())
        if len(name) < 3:
            raise serializers.ValidationError("El nombre debe tener al menos 3 caracteres.")
        queryset = Priority.objects.filter(name__iexact=name)
        if self.instance is not None:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("Ya existe una prioridad con ese nombre.")
        return name

    def validate_description(self, value):
        return value.strip()
