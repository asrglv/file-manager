from django.urls import path, include
from rest_framework.routers import SimpleRouter
from .views import FileAdminViewSet, MyFileViewSet, DownloadFileAPIView


router = SimpleRouter()
router.register(r'me', MyFileViewSet, basename='myfiles')
router.register(r'', FileAdminViewSet, basename='files')

urlpatterns = [
    path('download/', DownloadFileAPIView.as_view(), name='download'),
    path('', include(router.urls)),
]