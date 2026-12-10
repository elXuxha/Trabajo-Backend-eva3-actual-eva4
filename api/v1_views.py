import uuid
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from api.models import OperacionExterna
from api.partner_client import (
    obtener_token_partner,
    listar_productos_partner,
    listar_stock_critico_partner,
    listar_operaciones_partner,
    crear_operacion_partner,
)
from api.v1_serializers import (
    OperacionExternaInputSerializer,
    OperacionExternaSerializer,
    ProductoSerializerV1,
)
from catalog.models import Product


class AuthLoginView(TokenObtainPairView):
    permission_classes = [permissions.AllowAny]


class AuthRefreshView(TokenRefreshView):
    permission_classes = [permissions.AllowAny]


class ProductListViewV1(generics.ListAPIView):
    """Lista productos reales desde MySQL con filtros opcionales."""
    serializer_class = ProductoSerializerV1
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = Product.objects.select_related('category').order_by('id')
        sku = self.request.query_params.get('sku')
        category = self.request.query_params.get('category')
        is_active = self.request.query_params.get('is_active')
        min_stock = self.request.query_params.get('min_stock')

        if sku:
            qs = qs.filter(sku__icontains=sku)
        if category:
            qs = qs.filter(category__name__icontains=category)
        if is_active is not None:
            val = is_active.strip().lower()
            if val in ('true', '1', 'yes'):
                qs = qs.filter(is_active=True)
            elif val in ('false', '0', 'no'):
                qs = qs.filter(is_active=False)
        if min_stock is not None:
            try:
                qs = qs.filter(stock__gte=int(min_stock))
            except ValueError:
                pass
        return qs


class ProductDetailViewV1(generics.RetrieveAPIView):
    """Detalle de un producto específico por ID (404 si no existe)."""
    queryset = Product.objects.select_related('category')
    serializer_class = ProductoSerializerV1
    permission_classes = [permissions.IsAuthenticated]


class OperacionExternaListCreateView(generics.ListAPIView):
    """GET lista operaciones externas; POST registra reserva/reposición y actualiza stock."""
    serializer_class = OperacionExternaSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [permissions.IsAuthenticated(), permissions.IsAdminUser()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        qs = OperacionExterna.objects.select_related('producto', 'creado_por').order_by('-created_at')
        sistema_origen = self.request.query_params.get('sistema_origen')
        folio = self.request.query_params.get('folio')
        if sistema_origen:
            qs = qs.filter(sistema_origen__icontains=sistema_origen)
        if folio:
            qs = qs.filter(folio__icontains=folio)
        return qs

    def post(self, request, *args, **kwargs):
        serializer = OperacionExternaInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        with transaction.atomic():
            producto = get_object_or_404(
                Product.objects.select_for_update(),
                pk=data['producto_id'],
            )
            stock_anterior = producto.stock
            cantidad = data['cantidad']
            tipo = data['tipo']

            if tipo == 'reserva':
                if stock_anterior < cantidad:
                    return Response(
                        {'detail': 'Stock insuficiente.', 'stock_actual': stock_anterior},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                stock_nuevo = stock_anterior - cantidad
            else:
                stock_nuevo = stock_anterior + cantidad

            producto.stock = stock_nuevo
            producto.save(update_fields=['stock'])

            folio = f"EXT-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
            operacion = OperacionExterna.objects.create(
                folio=folio,
                producto=producto,
                tipo=tipo,
                cantidad=cantidad,
                sistema_origen=data['sistema_origen'],
                referencia_externa=data.get('referencia_externa', ''),
                stock_anterior=stock_anterior,
                stock_actual=stock_nuevo,
                creado_por=request.user,
            )

        out = OperacionExternaSerializer(operacion)
        return Response(out.data, status=status.HTTP_201_CREATED)


class PartnerProductListView(generics.ListAPIView):
    """GET /api/v1/integracion/productos/ - Lista productos del partner (Sucursal)."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        sku = request.GET.get("sku")
        try:
            data = listar_productos_partner(sku=sku)
            return Response(data, status=status.HTTP_200_OK)
        except Exception as e:
            if isinstance(e, PartnerClientError):
                return Response(
                    {"detail": str(e)},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )
            raise


class PartnerStockCriticalView(generics.ListAPIView):
    """GET /api/v1/integracion/stock-critico/ - Lista stock crítico del partner."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        try:
            data = listar_stock_critico_partner()
            return Response(data, status=status.HTTP_200_OK)
        except Exception as e:
            if isinstance(e, PartnerClientError):
                return Response(
                    {"detail": str(e)},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )
            raise


class PartnerOperacionesView(generics.ListAPIView):
    """GET /api/v1/integracion/operaciones/ - Lista operaciones del partner.
    
    POST /api/v1/integracion/operaciones/ - Crea reserva/reposición en el partner (solo staff).
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        sistema_origen = request.GET.get("sistema_origen")
        try:
            data = listar_operaciones_partner(sistema_origen=sistema_origen)
            return Response(data, status=status.HTTP_200_OK)
        except Exception as e:
            if isinstance(e, PartnerClientError):
                return Response(
                    {"detail": str(e)},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )
            raise

    def post(self, request):
        # Validar que el usuario sea staff
        if not request.user.is_staff:
            return Response(
                {"detail": "Acceso denegado. Solo usuarios staff pueden crear operaciones."},
                status=status.HTTP_403_FORBIDDEN,
            )

        # Validar datos de entrada
        producto_id = request.data.get("producto_id")
        tipo = request.data.get("tipo")
        cantidad = request.data.get("cantidad")
        
        if not producto_id or not tipo or not cantidad:
            return Response(
                {
                    "detail": "Faltan campos obligatorios. Se requieren: producto_id, tipo (reserva/reposicion), cantidad > 0."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            producto_id_int = int(producto_id)
            cantidad_int = int(cantidad)
        except ValueError:
            return Response(
                {
                    "detail": "producto_id y cantidad deben ser números enteros."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if cantidad_int <= 0:
            return Response(
                {"detail": "cantidad debe ser mayor a 0."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if tipo not in ("reserva", "reposicion"):
            return Response(
                {"detail": "tipo debe ser 'reserva' o 'reposicion'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            data = crear_operacion_partner(
                producto_id=producto_id_int,
                tipo=tipo,
                cantidad=cantidad_int,
                referencia_externa=request.data.get("referencia_externa", "INTEGRACION-MUSICPRO"),
                sistema_origen=request.data.get("sistema_origen", "musicpro_central"),
            )
            return Response(data, status=status.HTTP_201_CREATED)
        except PartnerClientError as e:
            # Devolver error controlado (503 para conexión fallida, 502 si el partner devuelve error)
            if "Conexión fallida" in str(e) or "Tiempo de espera agotado" in str(e):
                return Response(
                    {"detail": f"Error de conexión con el partner: {str(e)}"},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )
            else:
                # Error del partner (4xx) -> 502 Bad Gateway
                return Response(
                    {"detail": f"Error del partner: {str(e)}"},
                    status=status.HTTP_502_BAD_GATEWAY,
                )
        except Exception as e:
            # Cualquier otro error inesperado -> 503 (nunca 500 sin manejar)
            return Response(
                {"detail": f"Error interno al conectar con el partner: {str(e)}"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
