from rest_framework import viewsets, generics, status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from django.shortcuts import get_object_or_404

from api.serializers import UserMeSerializer, CategorySerializer, ProductSerializer
from accounts.models import User
from catalog.models import Category, Product


class UserMeViewSet(generics.RetrieveAPIView):
    """Endpoint para obtener los datos del usuario autenticado."""
    serializer_class = UserMeSerializer

    def get_object(self):
        user = self.request.user
        if not user.is_authenticated:
            return None
        return user


class CategoryListView(generics.ListAPIView):
    """Lista todas las categorías disponibles."""
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]


class ProductViewSet(viewsets.ModelViewSet):
    """CRUD completo para productos, protegido y restringido por rol."""
    queryset = Product.objects.filter(is_active=True).select_related('category')
    serializer_class = ProductSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    def perform_create(self, serializer):
        # Solo permitir creación/edición si el usuario es staff (admin)
        if not self.request.user.is_staff:
            from rest_framework.response import Response
            raise serializers.ValidationError("Acceso denegado. Solo personal de staff puede crear productos.")
        serializer.save()

    def perform_update(self, serializer):
        # Solo permitir edición si el usuario es staff (admin)
        if not self.request.user.is_staff:
            from rest_framework.response import Response
            raise serializers.ValidationError("Acceso denegado. Solo personal de staff puede editar productos.")
        serializer.save()

    def perform_partial_update(self, serializer):
        # Solo permitir modificación parcial si el usuario es staff (admin)
        if not self.request.user.is_staff:
            from rest_framework.response import Response
            raise serializers.ValidationError("Acceso denegado. Solo personal de staff puede modificar productos.")
        serializer.save()

    def perform_destroy(self, instance):
        # Solo permitir eliminación si el usuario es staff (admin)
        if not self.request.user.is_staff:
            from rest_framework.response import Response
            raise serializers.ValidationError("Acceso denegado. Solo personal de staff puede eliminar productos.")
        instance.delete()