from django.contrib import admin

from apps.priorities.models import Priority


@admin.register(Priority)
class PriorityAdmin(admin.ModelAdmin):
    """Administración de las prioridades de solicitudes."""

    list_display = ("name", "is_active", "updated_at", "updated_by")
    list_filter = ("is_active",)
    search_fields = ("name", "description")
    readonly_fields = ("created_at", "updated_at", "created_by", "updated_by")

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)
