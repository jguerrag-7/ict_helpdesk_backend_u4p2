from django.contrib import admin

from apps.tickets.models import Comment, Ticket


class CommentInline(admin.TabularInline):
    """Comentarios del ticket, solo para consulta."""

    model = Comment
    extra = 0
    can_delete = False
    readonly_fields = ("author", "body", "created_at")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    """Consulta de tickets. Se crean, asignan y atienden desde la API para respetar el flujo."""

    list_display = ("id", "title", "status", "priority", "category", "requester", "assigned_to", "created_at")
    list_filter = ("status", "priority", "category")
    search_fields = ("title", "description")
    list_select_related = ("priority", "category", "requester", "assigned_to")
    readonly_fields = ("created_at", "updated_at")
    inlines = (CommentInline,)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
