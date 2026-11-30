
from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.db.models import Sum

from .models import (
    Cart,
    CartItem,
    CustomUser,
    Order,
    OrderComment,
    OrderItem,
    Product,
    Category,
    ReturnRequest,
    Review,
    Wishlist,
)

User = get_user_model()


# Product List Serializer
class ProductListSerializer(serializers.ModelSerializer):
    category_slug = serializers.SlugRelatedField(
        source='category',
        slug_field='slug',
        read_only=True
    )

    class Meta:
        model = Product
        fields = ['id', 'name', 'slug', 'image', 'price', 'category_slug']


# Product Detail Serializer
class ProductDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "image",
            "price",
            "stock",
        ]


# Category List Serializer
class CategoryListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "image", "slug"]


# Category Detail Serializer
class CategoryDetailSerializer(serializers.ModelSerializer):
    products = ProductListSerializer(many=True, read_only=True)

    class Meta:
        model = Category
        fields = ["id", "name", "image", "products"]


# Cart Item Serializer
class CartItemSerializer(serializers.ModelSerializer):
    product = ProductListSerializer(read_only=True)
    sub_total = serializers.SerializerMethodField()

    class Meta:
        model = CartItem
        fields = ["id", "product", "quantity", "sub_total"]

    def get_sub_total(self, cartitem):
        return cartitem.product.price * cartitem.quantity


# Cart Serializer
class CartSerializer(serializers.ModelSerializer):
    cartitems = CartItemSerializer(many=True, read_only=True)
    cart_total = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = ["id", "cart_code", "cartitems", "cart_total"]

    def get_cart_total(self, cart):
        return sum(
            item.quantity * item.product.price
            for item in cart.cartitems.all()
        )


# Cart Stats Serializer
class CartStatSerializer(serializers.ModelSerializer):
    total_quantity = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = ["id", "cart_code", "total_quantity"]

    def get_total_quantity(self, cart):
        return sum(
            item.quantity
            for item in cart.cartitems.all()
        )


# User Serializer
class UserSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()

    class Meta:
        model = CustomUser
        fields = [
            'id',
            'username',
            'first_name',
            'last_name',
            'email',
            'profile_picture',
            'is_staff',
            'is_superuser',
            'role',
        ]
        read_only_fields = [
            'is_staff',
            'is_superuser',
            'role',
        ]

    def get_role(self, obj):
        if obj.is_superuser:
            return 'admin'

        if obj.groups.filter(name='Staff').exists():
            return 'staff'

        return 'customer'


# Review Serializer
class ReviewSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = Review
        fields = ["id", "user", "rating", "review", "created", "updated"]


# Wishlist Serializer
class WishlistSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    product = ProductListSerializer(read_only=True)

    class Meta:
        model = Wishlist
        fields = ["id", "user", "product", "created_at"]


# Register Serializer
class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'password',
            'first_name',
            'last_name'
        ]

    def create(self, validated_data):
        user = User.objects.create_user(**validated_data)
        return user


# Order Item Serializer
class OrderItemSerializer(serializers.ModelSerializer):
    product = ProductListSerializer(read_only=True)

    class Meta:
        model = OrderItem
        fields = ['id', 'product', 'quantity', 'unit_price', 'discount_amount']


# Order Serializer

class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            'id',
            'tracking_id',
            'stripe_checkout_id',
            'customer_name',
            'customer_email',
            'customer_phone',
            'shipping_address',
            'payment_method',
            'amount',
            'currency',
            'status',
            'courier',
            'courier_tracking_number',
            'created_at',
            'delivered_at',
            'items',
        ]

# Return Request Serializer

class ReturnRequestSerializer(serializers.ModelSerializer):
    product = ProductListSerializer(
        source="order_item.product",
        read_only=True
    )

    order_id = serializers.IntegerField(
        source="order.id",
        read_only=True
    )

    customer_name = serializers.CharField(
        source="order.customer_name",
        read_only=True
    )

    customer_email = serializers.CharField(
        source="order.customer_email",
        read_only=True
    )

    class Meta:
        model = ReturnRequest
        fields = [
            "id",
            "order_id",
            "order_item",
            "product",
            "customer_name",
            "customer_email",
            "request_type",
            "quantity",
            "reason",
            "product_image",
            "status",
            "return_courier",
            "return_tracking_number",
            "inspection_notes",
            "inspected_by",
            "inspected_at",
            "rejection_reason",
            "refund_amount",
            "refund_method",
            "refund_reference",
            "replacement_product",
            "replacement_courier",
            "replacement_tracking_number",
            "processed_by",
            "created_at",
            "updated_at",
            "completed_at",
        ]

        read_only_fields = [
            "id",
            "status",
            "return_courier",
            "return_tracking_number",
            "inspection_notes",
            "inspected_by",
            "inspected_at",
            "rejection_reason",
            "refund_amount",
            "refund_method",
            "refund_reference",
            "replacement_product",
            "replacement_courier",
            "replacement_tracking_number",
            "processed_by",
            "created_at",
            "updated_at",
            "completed_at",
        ]

    def validate(self, attrs):
        order_item = attrs["order_item"]
        order = order_item.order
        quantity = attrs["quantity"]

        # Only delivered orders can be returned
        if order.status != "delivered":
            raise serializers.ValidationError(
                "Return or exchange is only available for delivered orders."
            )

        # Delivery date must exist
        if not order.delivered_at:
            raise serializers.ValidationError(
                "Delivery date is unavailable. Please contact customer support."
            )

        # Return / Exchange allowed within 7 days
        return_deadline = order.delivered_at + timedelta(days=7)

        if timezone.now() > return_deadline:
            raise serializers.ValidationError(
                "Return or exchange is only available within 7 days of delivery. Your return period has expired."
            )

        # Validate quantity
        if quantity < 1:
            raise serializers.ValidationError(
                "Quantity must be at least 1."
            )

        if quantity > order_item.quantity:
            raise serializers.ValidationError(
                "Requested quantity exceeds the ordered quantity."
            )

        # Check previously requested quantities
        used_quantity = ReturnRequest.objects.filter(
            order_item=order_item
        ).exclude(
            status__in=["rejected", "cancelled"]
        ).aggregate(
            total=Sum("quantity")
        )["total"] or 0

        if used_quantity + quantity > order_item.quantity:
            raise serializers.ValidationError(
                "Some or all of this product quantity has already been requested for return."
            )

        return attrs

# Admin Product Serializer
class AdminProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "description",
            "slug",
            "image",
            "price",
            "featured",
            "category",
            "stock",
        ]


# Admin Category Serializer
class AdminCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = [
            "id",
            "name",
            "slug",
            "image",
        ]


# Staff Management Serializer
class StaffManagementSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "is_active",
            "role",
        ]

    def get_role(self, obj):
        if obj.is_superuser:
            return "super_admin"

        if obj.groups.filter(name="Staff").exists():
            return "staff"

        return "customer"


# Order Comment Serializer
class OrderCommentSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(
        source="author.username",
        read_only=True
    )

    class Meta:
        model = OrderComment
        fields = [
            "id",
            "author_name",
            "body",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "author_name",
            "created_at",
            "updated_at",
        ]
