from django.urls import path, include
from rest_framework.routers import SimpleRouter
from .views import FileAdminViewSet, MyFileViewSet, DownloadFileAPIView, FileSearchAPIView


router = SimpleRouter()
router.register(r'me', MyFileViewSet, basename='myfiles')
router.register(r'', FileAdminViewSet, basename='files')

urlpatterns = [
    path('search/', FileSearchAPIView.as_view(), name='search'),
    path('download/', DownloadFileAPIView.as_view(), name='download'),
    path('', include(router.urls)),
]