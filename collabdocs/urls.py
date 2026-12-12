from rest_framework.routers import DefaultRouter

from .views import (
    UserViewSet,
    WorkspaceViewSet,
    DocumentViewSet,
)

router = DefaultRouter()

router.register(r"users", UserViewSet, basename="user")
router.register(r"workspaces", WorkspaceViewSet, basename="workspace")
router.register(r"documents", DocumentViewSet, basename="document")

urlpatterns = router.urls
