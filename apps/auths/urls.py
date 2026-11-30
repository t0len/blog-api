"""Auth API routes. Endpoints have no trailing slash"""

from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.auths.views import HeaderTokenRefreshView, UserViewSet

router = DefaultRouter(trailing_slash = False)
router.register('users', UserViewSet, basename='user')

urlpatterns = [
    path('token/refresh', HeaderTokenRefreshView.as_view(), name='token_refresh'),
    *router.urls,
    ]