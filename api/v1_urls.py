from django.urls import path
from api.v1_views import (
    AuthLoginView,
    AuthRefreshView,
    ProductListViewV1,
    ProductDetailViewV1,
    OperacionExternaListCreateView,
    PartnerProductListView,
    PartnerStockCriticalView,
    PartnerOperacionesView,
)

urlpatterns = [
    path('auth/login/', AuthLoginView.as_view(), name='v1-auth-login'),
    path('auth/refresh/', AuthRefreshView.as_view(), name='v1-auth-refresh'),
    path('productos/', ProductListViewV1.as_view(), name='v1-producto-list'),
    path('productos/<int:pk>/', ProductDetailViewV1.as_view(), name='v1-producto-detail'),
    path('operaciones/', OperacionExternaListCreateView.as_view(), name='v1-operaciones'),
    # Endpoints de integración con partner (Sucursal/Rodrigo) - Puerto 8001
    path('integracion/productos/', PartnerProductListView.as_view(), name='v1-integracion-productos'),
    path('integracion/stock-critico/', PartnerStockCriticalView.as_view(), name='v1-integracion-stock-critico'),
    path('integracion/operaciones/', PartnerOperacionesView.as_view(), name='v1-integracion-operaciones'),
]
