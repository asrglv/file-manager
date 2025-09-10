from django.http import FileResponse
from django.contrib.postgres.search import TrigramSimilarity
from django.shortcuts import get_object_or_404
from rest_framework.viewsets import ModelViewSet
from rest_framework.pagination import PageNumberPagination
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.generics import GenericAPIView
from rest_framework.exceptions import MethodNotAllowed
from rest_framework.response import Response
from rest_framework import status
from files.models import File
from files.api.permissions import IsOwner
from .serializers import (FileAdminReadSerializer,
                          FileAdminUpdateSerializer,
                          FileReadSerializer,
                          FileCreateSerializer,
                          DownloadFileSerializer,)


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
        """
        Return queryset for all files.

        Return queryset by filters: owner, status.
        """
        queryset = File.objects.all()
        file_status = self.request.query_params.get('status', None)
        file_owner = self.request.query_params.get('owner', None)
        if file_owner is not None:
            queryset = queryset.filter(owner__email=file_owner)
        if file_status is not None:
            if file_status == 'active':
                queryset = queryset.filter(active=True)
            elif file_status == 'disabled':
                queryset = queryset.filter(active=False)
        return queryset

    def get_serializer_class(self):
        if self.action in ['list', 'retrieve']:
            return FileAdminReadSerializer
        elif self.action == 'create':
            return FileCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return FileAdminUpdateSerializer
        return NotFound('Method not allowed')


class MyFileViewSet(ModelViewSet):
    """
    API endpoint for managing owners files.

    Provides list, retrieve, create, and delete actions.
    """
    pagination_class = FilePagination
    permission_classes = [IsAuthenticated, IsOwner]
    http_method_names = ['get', 'post', 'delete', 'head', 'options']

    def get_queryset(self):
        user = self.request.user
        return File.objects.filter(owner=user, active=True)

    def get_serializer_class(self):
        if self.action in ['list', 'retrieve']:
            return FileReadSerializer
        elif self.action == 'create':
            return FileCreateSerializer

    def update(self, request, *args, **kwargs):
        raise MethodNotAllowed("Method not allowed")

    def partial_update(self, request, *args, **kwargs):
        raise MethodNotAllowed("Method not allowed")


class DownloadFileAPIView(GenericAPIView):
    """
    API endpoint for downloading files.
    """
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        return DownloadFileSerializer

    def post(self, request, *args, **kwargs):
        serializer = DownloadFileSerializer(data=request.data)
        if serializer.is_valid(raise_exception=True):
            file_id = serializer.data['file_id']
            file = get_object_or_404(File,
                                     pk=file_id,
                                     active=True,
                                     owner=request.user)
            return FileResponse(file.file,
                                as_attachment=True,
                                filename=file.filename)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class FileSearchAPIView(GenericAPIView):
    """
    Endpoint for searching files.
    """
    pagination_class = FilePagination
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        query = request.query_params.get('query', None)
        paginator = self.pagination_class()

        if query is not None:
            search_result = File.objects.annotate(
                similarity=TrigramSimilarity('filename', query)
            ).filter(active=True, owner=request.user, similarity__gte=0.1
                     ).order_by('-similarity')

            page = paginator.paginate_queryset(search_result, request)
            serializer = self.get_serializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)

        page = paginator.paginate_queryset(File.objects.none(), request)
        serializer = self.get_serializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def get_queryset(self):
        return File.objects.filter(active=True)

    def get_serializer_class(self):
        if self.request.user.is_superuser:
            return FileAdminReadSerializer
        return FileReadSerializer
