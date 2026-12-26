from rest_framework.routers import SimpleRouter

from apps.priorities.controllers import PriorityViewSet

app_name = "priorities"

router = SimpleRouter()
router.register("priorities", PriorityViewSet, basename="priority")

urlpatterns = router.urls
