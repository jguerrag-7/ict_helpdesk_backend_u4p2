from django.db import transaction
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.accounts.policies import AccessPolicy
from apps.core.mixins import RolePermissionMixin
from apps.tickets.models import Ticket, TicketStatus
from apps.tickets.permissions import HasTicketAccess
from apps.tickets.policies import TicketPolicy
from apps.tickets.serializers import (
    CommentSerializer,
    TicketCreateSerializer,
    TicketSerializer,
    TicketUpdateSerializer,
)


class TicketViewSet(
    RolePermissionMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    """Crea, consulta, asigna y atiende los tickets según el rol."""

    queryset = Ticket.objects.select_related("category", "priority", "requester", "assigned_to")
    role_permissions = {
        "list": AccessPolicy.TICKET_READ,
        "retrieve": AccessPolicy.TICKET_READ,
        "create": AccessPolicy.TICKET_CREATE,
        "partial_update": AccessPolicy.TICKET_UPDATE,
        "comments": AccessPolicy.TICKET_READ,
    }
    search_fields = ("title", "description")
    ordering_fields = ("created_at", "updated_at", "title", "priority", "status")
    ordering = ("-created_at", "-id")
    id_filters = ("category", "priority", "assigned_to")

    def get_permissions(self):
        return [*super().get_permissions(), HasTicketAccess()]

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.action == "list":
            return self.filter_by_params(queryset.visible_to(self.request.user))
        if self.action == "partial_update":
            return queryset.select_for_update(of=("self",))
        return queryset

    def filter_by_params(self, queryset):
        """Aplica los filtros de la dirección e ignora los valores no válidos."""
        params = self.request.query_params
        if params.get("status") in TicketStatus.values:
            queryset = queryset.filter(status=params["status"])
        if params.get("assigned_to") == "none":
            queryset = queryset.filter(assigned_to__isnull=True)
        for field in self.id_filters:
            value = params.get(field, "")
            if value.isdecimal():
                queryset = queryset.filter(**{field: int(value)})
        return queryset

    def get_serializer_class(self):
        if self.action == "create":
            return TicketCreateSerializer
        if self.action == "partial_update":
            return TicketUpdateSerializer
        if self.action == "comments":
            return CommentSerializer
        return TicketSerializer

    def get_serializer_context(self):
        return {**super().get_serializer_context(), "policy": TicketPolicy(self.request.user)}

    def perform_create(self, serializer):
        serializer.save(requester=self.request.user)

    @transaction.atomic
    def partial_update(self, request, *args, **kwargs):
        """Asigna el ticket o cambia su estado, sin que dos cambios simultáneos se pisen."""
        serializer = self.get_serializer(self.get_object(), data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    @action(detail=True, methods=["get", "post"], filter_backends=())
    def comments(self, request, pk=None):
        """Lista los comentarios del ticket o agrega uno."""
        ticket = self.get_object()
        if request.method == "POST":
            context = {**self.get_serializer_context(), "ticket": ticket}
            serializer = CommentSerializer(data=request.data, context=context)
            serializer.is_valid(raise_exception=True)
            serializer.save(ticket=ticket, author=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        page = self.paginate_queryset(ticket.comments.select_related("author"))
        return self.get_paginated_response(self.get_serializer(page, many=True).data)
