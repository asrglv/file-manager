from rest_framework.viewsets import ModelViewSet
from rest_framework.pagination import PageNumberPagination
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAdminUser
from files.models import File
from files.api.permissions import IsOwner
from .serializers import (FileAdminReadSerializer,
                          FileAdminUpdateSerializer,
                          FileReadSerializer,
                          FileCreateSerializer,)


class FilePagination(PageNumberPagination):
    """
    Pagination class for the FileViewSet.
    """
    page_size = 20
    max_page_size = 50
    page_size_query_param = 'page_size'

    def paginate_queryset(self, queryset, request, view=None):
        """
        Redefine method for safe pagination with fallback invalid pages.
        """
        try:
            return super().paginate_queryset(queryset, request, view)
        except NotFound:
            page = request.GET.get('page')
            request._request.GET = request._request.GET.copy()

            if not page.isdigit():
                request.GET['page'] = 1
            else:
                last_page = (queryset.count() - 1) // self.page_size + 1
                request.GET['page'] = last_page
            return super().paginate_queryset(queryset, request, view)


class FileAdminViewSet(ModelViewSet):
    """
    API endpoint for managing files.

    Used only by admins.
    Provides list, retrieve, create, update, and delete actions.
    """
    pagination_class = FilePagination
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        return File.objects.all()

    def get_serializer_class(self):
        if self.action in ['list', 'retrieve']:
            return FileAdminReadSerializer
        elif self.action == 'create':
            return FileCreateSerializer
        elif self.action == 'update':
            return FileAdminUpdateSerializer
        return NotFound('Method not allowed')


class MyFileViewSet(ModelViewSet):
    """
    API endpoint for managing owners files.

    Provides list, retrieve, create, and delete actions.
    """
    pagination_class = FilePagination
    permission_classes = [IsOwner]

    def get_queryset(self):
        user = self.request.user
        return File.objects.filter(owner=user, active=True)

    def get_serializer_class(self):
        if self.action in ['list', 'retrieve']:
            return FileReadSerializer
        elif self.action == 'create':
            return FileCreateSerializer
        return NotFound('Method not allowed')