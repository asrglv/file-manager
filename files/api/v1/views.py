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
from drf_spectacular.utils import (extend_schema,
                                   extend_schema_view,
                                   OpenApiParameter,
                                   OpenApiTypes,)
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


@extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter(
                name='owner',
                location=OpenApiParameter.QUERY,
                type=OpenApiTypes.STR,
                description='Owner of the file.',
            ),
            OpenApiParameter(
                name='status',
                location=OpenApiParameter.QUERY,
                type=OpenApiTypes.STR,
                description='Status of the file.',
            ),
        ]
    ),
)
class FileAdminViewSet(ModelViewSet):
    """
    API endpoint for managing files.

    Used only by admins.
    Provides list, retrieve, create, update, and delete actions.
    Filtering by parameters is available:
    owner - user's email is expected,
    status - values are expected all, active, disabled
    """
    pagination_class = FilePagination
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        """
        Return queryset for all files.

        Return queryset by filters: owner, status.
        """
        queryset = File.objects.select_related('owner')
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
    # permission_classes = [IsAuthenticated]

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


@extend_schema(
    parameters=[
        OpenApiParameter(
            name='query',
            location=OpenApiParameter.QUERY,
            type=OpenApiTypes.STR,
            description='Search query.',
        ),
        OpenApiParameter(
            name='owner',
            location=OpenApiParameter.QUERY,
            type=OpenApiTypes.STR,
            description='Owner of the file.',
        ),
        OpenApiParameter(
            name='status',
            location=OpenApiParameter.QUERY,
            type=OpenApiTypes.STR,
            description='Active status of the file.',
        ),
    ]
)
class FileSearchAPIView(GenericAPIView):
    """
    Endpoint for searching files.

    Common users can only search for their available files.
    Advanced search is available to users with administrator permissions when
    using the following parameters:
    owner - user's email is expected,
    status - values are expected all, active, disabled
    """
    pagination_class = FilePagination
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        paginator = self.pagination_class()
        queryset = self.get_queryset()
        query = request.query_params.get('query', None)

        owner = request.query_params.get('owner', None)
        owner = request.user if owner is None else owner.lower()

        # Get active param if user is superuser, else active
        if request.user.is_superuser:
            param_status = request.query_params.get('status', None)
            if param_status is None or param_status.lower() == 'active':
                active = [True]
            elif param_status.lower() == 'disabled':
                active = [False]
            else:
                active = [True, False]
        else:
            active = [True]

        if query is not None:
            if not request.user.is_superuser or owner == 'all':
                search_result = queryset.annotate(
                    similarity=TrigramSimilarity('filename', query)
                ).filter(
                    active__in=active, similarity__gte=0.1,
                         ).order_by('-similarity')
            else:
                search_result = queryset.annotate(
                    similarity=TrigramSimilarity('filename', query)
                ).filter(
                    active__in=active, similarity__gte=0.1, owner__email=owner
                         ).order_by('-similarity')

            page = paginator.paginate_queryset(search_result, request)
            serializer = self.get_serializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)

        # Return empty list if query param is None.
        page = paginator.paginate_queryset(File.objects.none(), request)
        serializer = self.get_serializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def get_queryset(self):
        if self.request.user.is_superuser:
            return File.objects.all()
        return File.objects.filter(active=True, owner=self.request.user)

    def get_serializer_class(self):
        if self.request.user.is_superuser:
            return FileAdminReadSerializer
        return FileReadSerializer
