from django.urls import path, include
from rest_framework.routers import SimpleRouter
from rest_framework_simplejwt.views import (TokenObtainPairView,
                                            TokenRefreshView,
                                            TokenBlacklistView,)
from .views import UserViewSet, UserChangePasswordAPIView


router = SimpleRouter()
router.register(r'users', UserViewSet, basename='users')


urlpatterns = [
    path('auth/token/', TokenObtainPairView.as_view(),
         name='token_obtain_pair'),
    path('auth/refresh/', TokenRefreshView.as_view(),
         name='token_refresh'),
    path('auth/blacklist/', TokenBlacklistView.as_view(),
         name='token_blacklist'),
    path('auth/change-password/', UserChangePasswordAPIView.as_view(),
         name='change-password' ),
    path('users/', include(router.urls)),
]