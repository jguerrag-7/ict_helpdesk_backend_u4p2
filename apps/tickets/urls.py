from rest_framework.routers import SimpleRouter

from apps.tickets.controllers import TicketViewSet

app_name = "tickets"

router = SimpleRouter()
router.register("tickets", TicketViewSet, basename="ticket")

urlpatterns = router.urls
