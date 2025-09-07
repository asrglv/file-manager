from django.urls import path, include
from rest_framework.routers import SimpleRouter
from .views import FileAdminViewSet, MyFileViewSet


router = SimpleRouter()
router.register(r'me', MyFileViewSet, basename='myfiles')
router.register(r'', FileAdminViewSet, basename='files')

urlpatterns = [
    path('', include(router.urls)),
]