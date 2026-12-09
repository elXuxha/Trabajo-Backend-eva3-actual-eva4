from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework.routers import DefaultRouter
from django.urls import path, include

from api.views_v0 import UserMeViewSet, CategoryListView, ProductViewSet

router = DefaultRouter()
# Registrar SOLO el ViewSet de productos en el router para evitar AttributeError
router.register(r'productos', ProductViewSet, basename='producto')


urlpatterns = [
    # Autenticación JWT (sin protección de permisos)
    path('auth/login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # Endpoints protegidos y públicos definidos explícitamente (no ViewSet)
    path('auth/me/', UserMeViewSet.as_view(), name='auth_me'),
    path('categorias/', CategoryListView.as_view(), name='category_list'),
    # Incluir el router en la raíz vacía ('') para que las rutas sean /api/v0/productos/...
    path('', include(router.urls)),
]