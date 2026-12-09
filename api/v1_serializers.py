from rest_framework import serializers
from api.models import OperacionExterna
from catalog.models import Product


class ProductoSerializerV1(serializers.ModelSerializer):
    category_name = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = ('id', 'sku', 'name', 'category_name', 'price', 'stock', 'is_active')
        read_only_fields = fields

    def get_category_name(self, obj):
        return obj.category.name if obj.category else None


class OperacionExternaSerializer(serializers.ModelSerializer):
    producto_id = serializers.IntegerField(source='producto.id', read_only=True)
    sku = serializers.CharField(source='producto.sku', read_only=True)
    creado_por = serializers.SerializerMethodField()

    class Meta:
        model = OperacionExterna
        fields = (
            'id',
            'folio',
            'producto_id',
            'sku',
            'tipo',
            'cantidad',
            'sistema_origen',
            'referencia_externa',
            'stock_anterior',
            'stock_actual',
            'creado_por',
            'created_at',
        )

    def get_creado_por(self, obj):
        return obj.creado_por.username if obj.creado_por else None


class OperacionExternaInputSerializer(serializers.Serializer):
    producto_id = serializers.IntegerField(min_value=1)
    tipo = serializers.ChoiceField(
        choices=[('reserva', 'Reserva/Descuento'), ('reposicion', 'Reposición/Ingreso')]
    )
    cantidad = serializers.IntegerField(min_value=1)
    sistema_origen = serializers.CharField(max_length=60, allow_blank=False, trim_whitespace=True)
    referencia_externa = serializers.CharField(
        max_length=80, required=False, allow_blank=True, default=''
    )