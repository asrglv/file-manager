from rest_framework.viewsets import ModelViewSet
from rest_framework.generics import GenericAPIView
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from rest_framework import status
from accounts.models import User
from accounts.api.permissions import IsOwnerOrReadOnly
from .serializers import (UserAdminSerializer,
                          UserReadSerializer,
                          UserCreateSerializer,
                          UserChangePasswordSerializer,)


class UserPagination(PageNumberPagination):
    """
    Pagination class for the UserViewSet.
    """
    page_size = 20
    max_page_size = 100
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


class UserViewSet(ModelViewSet):
    """
    API endpoint for managing users.

    Provides list, retrieve, create, update, and delete actions for superusers.
    Provides list, retrieve, and delete actions for common users and owners.
    """
    pagination_class = UserPagination
    permission_classes = [IsOwnerOrReadOnly]

    def get_queryset(self):
        if self.request.user.is_authenticated:
            active = self.request.query_params.get('status', None)
            if active is not None:
                if active == 'all':
                    return User.objects.all()
                elif active == 'active':
                    return User.objects.filter(is_active=True)
                elif active == 'disable':
                    return User.objects.filter(is_active=False)
        return User.objects.filter(is_active=True)

    def get_serializer_class(self):
        if self.request.user.is_superuser:
            return UserAdminSerializer
        if self.action in ['list', 'retrieve']:
            return UserReadSerializer
        elif self.action == 'create':
            return UserCreateSerializer
        return NotFound('Method not allowed')


class UserChangePasswordAPIView(GenericAPIView):
    """
    API endpoint for changing password.
    """
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid(raise_exception=True):
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def get_serializer_class(self):
        return UserChangePasswordSerializer