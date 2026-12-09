import random
from django.utils.text import slugify
from rest_framework import serializers
from accounts.models import User
from catalog.models import Category, Product


class UserMeSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'first_name', 'last_name', 'user_type', 'is_staff')


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ('id', 'name', 'slug')


class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = Product
        fields = (
            'id', 'name', 'slug', 'sku', 'description', 'short_description',
            'price', 'original_price', 'category', 'brand', 'stock',
            'min_stock', 'weight', 'is_active', 'is_featured', 'is_new',
            'is_on_sale', 'views_count', 'category_name'
        )
        read_only_fields = ('slug', 'views_count')

    def create(self, validated_data):
        if not validated_data.get('slug'):
            validated_data['slug'] = self.generate_unique_slug(validated_data.get('name', 'producto'))
        return Product.objects.create(**validated_data)

    def generate_unique_slug(self, name):
        base_slug = slugify(name) or 'producto'
        slug = base_slug
        while Product.objects.filter(slug=slug).exists():
            slug = f'{base_slug}-{random.randint(100, 999)}'
        return slug

    def validate(self, data):
        if 'price' in data and data['price'] is not None and data['price'] <= 0:
            raise serializers.ValidationError({'price': 'El precio debe ser mayor que cero.'})
        if 'stock' in data and data['stock'] is not None and data['stock'] < 0:
            raise serializers.ValidationError({'stock': 'El stock no puede ser negativo.'})
        return data