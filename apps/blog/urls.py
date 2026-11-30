"""Blog API routes. Endpoints have no trailing slash"""

from rest_framework.routers import DefaultRouter
from apps.blog.views import CategoryViewSet, PostViewSet, TagViewSet

router = DefaultRouter(trailing_slash=False)
router.register('categories', CategoryViewSet, basename='category')
router.register('tags', TagViewSet, basename='tag')
router.register('posts', PostViewSet, basename='post')

urlpatterns = router.urls