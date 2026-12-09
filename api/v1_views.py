import uuid
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from api.models import OperacionExterna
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