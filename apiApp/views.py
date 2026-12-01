
from decimal import Decimal, InvalidOperation
from django.contrib.auth import get_user_model
from django.shortcuts import render
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from .models import Cart, CartItem, Category, Order, OrderComment, OrderItem, Product, ReturnRequest, Review, Wishlist, DeliveryCharge, Coupon
from .serializers import (
    AdminCategorySerializer,
    AdminProductSerializer,
    CartItemSerializer,
    CartSerializer,
    OrderCommentSerializer,
    OrderSerializer,
    ProductListSerializer,
    ProductDetailSerializer,
    CategoryListSerializer,
    CategoryDetailSerializer,
    ReturnRequestSerializer,
    ReviewSerializer,
    StaffManagementSerializer,
    UserSerializer,
    WishlistSerializer,
    RegisterSerializer,
)
from django.db.models import Q, Count, Sum
import stripe
from django.conf import settings

from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt

from rest_framework.authtoken.models import Token
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated

from django.shortcuts import get_object_or_404
from .permissions import IsStaffOrSuperAdmin, IsSuperAdmin

from django.db.models.functions import TruncMonth
from django.utils import timezone
from datetime import timedelta
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.contrib.auth.models import Group

import secrets

from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth.password_validation import validate_password
from django.core.mail import send_mail
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from .models import PendingRegistration, PasswordResetOTP
stripe.api_key = settings.STRIPE_SECRET_KEY
User = get_user_model()

import logging

logger = logging.getLogger(__name__)

# Create your views here.

@api_view(['GET'])
def product_list(request):
    products = Product.objects.filter(featured=True)
    serializer = ProductListSerializer(products, many=True)
    return Response(serializer.data)


@api_view(['GET'])
def product_detail(request, slug):
    product = Product.objects.get(slug=slug)
    serializer = ProductDetailSerializer(product)
    return Response(serializer.data)


@api_view(['GET'])
def category_list(request):
    categories = Category.objects.all()
    serializer = CategoryListSerializer(categories, many=True)
    return Response(serializer.data)


@api_view(['GET'])
def category_detail(request, slug):
    category = Category.objects.get(slug=slug)
    serializer = CategoryDetailSerializer(category)
    return Response(serializer.data)


@api_view(["POST"])
def add_to_cart(request):
    cart_code = request.data.get("cart_code")
    product_id = request.data.get("product_id")

    cart, created = Cart.objects.get_or_create(
        cart_code=cart_code
    )

    product = Product.objects.get(id=product_id)

    cartitem, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product
    )

    if not created:
        cartitem.quantity += 1
    else:
        cartitem.quantity = 1

    cartitem.save()

    serializer = CartSerializer(cart)
    return Response(serializer.data)

@api_view(["PUT"])
def update_cart_item(request):
    cartitem_id = request.data.get("item_id")
    quantity = request.data.get("quantity")

    quantity = int(quantity)

    cartitem = CartItem.objects.get(id=cartitem_id)
    cartitem.quantity = quantity
    cartitem.save()

    serializer = CartItemSerializer(cartitem)
    return Response({"data": serializer.data, "message": "Cart item updated successfully"})


@api_view(["POST"])
def add_review(request):

    product_id = request.data.get("product_id")
    email = request.data.get("email")
    rating = request.data.get("rating")
    review_text = request.data.get("review")

    product = Product.objects.get(id=product_id)
    user = User.objects.get(email=email)

    if Review.objects.filter(product=product, user=user).exists():
        return Response({"message": "You have already reviewed this product."})

    review = Review.objects.create(
        product=product,
        user=user,
        rating=rating,
        review=review_text
    )

    serializer = ReviewSerializer(review)

    return Response({
        "data": serializer.data,
        "message": "Review added successfully"
    })

@api_view(["PUT"])
def update_review(request, pk):
    review = Review.objects.get(id=pk)
    rating = request.data.get("rating")
    review_text = request.data.get("review")
    review.rating = rating
    review.review = review_text
    review.save()
    serializer = ReviewSerializer(review)
    return Response({
        "data": serializer.data,
        "message": "Review updated successfully"
    })


@api_view(["DELETE"])
def delete_review(request, pk):
    review = Review.objects.get(id=pk)
    review.delete()
    return Response({
        "message": "Review deleted successfully"
    })


@api_view(["DELETE"])
def delete_cartitem(request, pk):
    cartitem = CartItem.objects.get(id=pk)
    cartitem.delete()
    return Response({
        "message": "Cart item deleted successfully"
    })

@api_view(['POST'])
def add_to_wishlist(request):
    email = request.data.get("email")
    product_id = request.data.get("product_id")

    user = User.objects.get(email=email)
    product = Product.objects.get(id=product_id)

    wishlist = Wishlist.objects.filter(user=user, product=product)
    if wishlist:
        wishlist.delete()
        return Response("Wishlist item removed successfully.", status=200)

    new_wishlist = Wishlist.objects.create(user=user, product=product)
    serializer = WishlistSerializer(new_wishlist)
    return Response(serializer.data, status=201)


@api_view(['GET'])
def product_search(request):
    query = request.query_params.get("query")

    if not query:
        return Response("No Query provided.", status=400)

    products = Product.objects.filter(
        Q(name__icontains=query) |
        Q(description__icontains=query) |
        Q(category__name__icontains=query)
    )

    serializer = ProductListSerializer(products, many=True)
    return Response(serializer.data)




@api_view(["POST"])
def create_checkout_session(request):
    cart_code = request.data.get("cart_code")
    email = request.data.get("email")
    name = request.data.get("name")
    phone = request.data.get("phone")
    address = request.data.get("address")
    payment_method = request.data.get("payment_method")

    delivery_area = request.data.get("delivery_area")
    coupon_code = (
        request.data.get("coupon_code") or ""
    ).strip().upper()

    if not all([
        cart_code, email, name, phone,
        address, payment_method, delivery_area
    ]):
        return Response(
            {"error": "Please provide all checkout details."},
            status=400
        )

    if payment_method not in ["cod", "stripe"]:
        return Response(
            {"error": "Invalid payment method."},
            status=400
        )

    if delivery_area not in ["dhaka", "outside"]:
        return Response(
            {"error": "Invalid delivery area."},
            status=400
        )

    if len(address) > 500:
        return Response(
            {"error": "Address must be 500 characters or less."},
            status=400
        )

    cart = get_object_or_404(Cart, cart_code=cart_code)

    cartitems = list(
        cart.cartitems.select_related("product").all()
    )

    if not cartitems:
        return Response(
            {"error": "Your cart is empty."},
            status=400
        )

    # Product price snapshot
    order_items_data = [
        {
            "product": item.product,
            "quantity": item.quantity,
            "unit_price": item.product.price,
        }
        for item in cartitems
    ]

    subtotal = sum(
        (
            item["unit_price"] * item["quantity"]
            for item in order_items_data
        ),
        Decimal("0.00")
    )

    delivery = DeliveryCharge.objects.filter(
        area=delivery_area
    ).first()

    if not delivery:
        return Response(
            {"error": "Delivery charge is not configured."},
            status=400
        )

    delivery_charge = delivery.charge

    coupon = None
    discount_amount = Decimal("0.00")

    # Coupon validation
    if coupon_code:
        coupon = Coupon.objects.filter(
            code__iexact=coupon_code
        ).first()

        if not coupon:
            return Response(
                {"error": "Invalid coupon code."},
                status=400
            )

        now = timezone.now()

        if not coupon.is_active:
            return Response(
                {"error": "This coupon is inactive."},
                status=400
            )

        if coupon.valid_from > now:
            return Response(
                {"error": "This coupon is not active yet."},
                status=400
            )

        if coupon.valid_until and coupon.valid_until < now:
            return Response(
                {"error": "This coupon has expired."},
                status=400
            )

        if (
            coupon.usage_limit is not None
            and coupon.used_count >= coupon.usage_limit
        ):
            return Response(
                {"error": "Coupon usage limit reached."},
                status=400
            )

        if subtotal < coupon.minimum_order_amount:
            return Response(
                {
                    "error": (
                        f"Minimum order amount is "
                        f"৳{coupon.minimum_order_amount}."
                    )
                },
                status=400
            )

        if coupon_already_used(coupon, email):
            return Response(
                {"error": "You have already used this coupon."},
                status=400
            )

        if coupon.discount_type == "percentage":
            discount_amount = (
                subtotal * coupon.discount_value / Decimal("100")
            ).quantize(Decimal("0.01"))

        elif coupon.discount_type == "fixed":
            discount_amount = coupon.discount_value

        if coupon.max_discount is not None:
            discount_amount = min(
                discount_amount,
                coupon.max_discount
            )

        discount_amount = min(discount_amount, subtotal)

    total_amount = (
        subtotal - discount_amount + delivery_charge
    )

    # COD
    if payment_method == "cod":
        try:
            with transaction.atomic():

                # প্রথমে stock check এবং deduction
                order_items_data = deduct_order_stock(
                    order_items_data
                )

                order = Order.objects.create(
                    amount=total_amount,
                    subtotal=subtotal,
                    discount_amount=discount_amount,
                    delivery_charge=delivery_charge,
                    delivery_area=delivery_area,
                    coupon=coupon,
                    currency="bdt",
                    customer_name=name,
                    customer_email=email,
                    customer_phone=phone,
                    shipping_address=address,
                    payment_method="cod",
                    status="pending"
                )

                create_order_items_with_discount(
                    order,
                    order_items_data,
                    discount_amount
                )

                if coupon:
                    coupon.used_count += 1
                    coupon.save(update_fields=["used_count"])

                cart.cartitems.all().delete()

        except ValueError as e:
            return Response(
                {"error": str(e)},
                status=400
            )

        send_order_email(order, "created")

        return Response(
            {
                "message": "COD order placed successfully.",
                "order_id": order.id,
                "tracking_id": order.tracking_id,
                "subtotal": str(subtotal),
                "discount_amount": str(discount_amount),
                "delivery_charge": str(delivery_charge),
                "total_amount": str(total_amount),
                "delivery_area": delivery_area,
                "coupon": coupon.code if coupon else None,
                "status": order.status,
                "payment_method": order.payment_method
            },
            status=201
        )

    # Stripe
    try:
        line_items = []

        for item in order_items_data:
            line_items.append({
                "price_data": {
                    "currency": "bdt",
                    "product_data": {
                        "name": item["product"].name,
                        "metadata": {
                            "product_id": str(item["product"].id)
                        }
                    },
                    "unit_amount": int(
                        item["unit_price"] * 100
                    ),
                },
                "quantity": item["quantity"],
            })

        shipping_options = [
            {
                "shipping_rate_data": {
                    "type": "fixed_amount",
                    "fixed_amount": {
                        "amount": int(delivery_charge * 100),
                        "currency": "bdt",
                    },
                    "display_name": "Delivery Charge",
                }
            }
        ]

        session_data = {
            "line_items": line_items,
            "mode": "payment",
            "customer_email": email,
            "shipping_options": shipping_options,
            "metadata": {
                "cart_code": cart_code,
                "customer_name": name,
                "customer_email": email,
                "customer_phone": phone,
                "shipping_address": address,
                "subtotal": str(subtotal),
                "discount_amount": str(discount_amount),
                "delivery_charge": str(delivery_charge),
                "delivery_area": delivery_area,
                "coupon_id": str(coupon.id) if coupon else "",
            },
            "success_url": (
                "http://localhost:5173/success"
                "?session_id={CHECKOUT_SESSION_ID}"
            ),
            "cancel_url": "http://localhost:5173/cancel",
        }

        if coupon and discount_amount > 0:
            stripe_coupon = stripe.Coupon.create(
                amount_off=int(discount_amount * 100),
                currency="bdt",
                duration="once",
                name=f"Coupon {coupon.code}"
            )

            session_data["discounts"] = [
                {"coupon": stripe_coupon.id}
            ]

        checkout_session = stripe.checkout.Session.create(
            **session_data
        )

        return Response({
            "message": "Stripe checkout session created.",
            "checkout_url": checkout_session.url,
            "session_id": checkout_session.id,
            "subtotal": str(subtotal),
            "discount_amount": str(discount_amount),
            "delivery_charge": str(delivery_charge),
            "total_amount": str(total_amount),
        })

    except Exception as e:
        return Response({"error": str(e)}, status=400)



def deduct_order_stock(order_items_data):
    quantities = {}

    # একই product একাধিকবার থাকলে quantity যোগ করবে
    for item in order_items_data:
        product_id = item["product"].id
        quantities[product_id] = (
            quantities.get(product_id, 0) + item["quantity"]
        )

    # Database থেকে Product row lock করবে
    products = Product.objects.select_for_update().filter(
        id__in=quantities.keys()
    ).order_by("id")

    product_map = {
        product.id: product
        for product in products
    }

    # সব product পাওয়া গেছে কি না
    for product_id, quantity in quantities.items():
        product = product_map.get(product_id)

        if not product:
            raise ValueError(
                f"Product {product_id} does not exist."
            )

        if product.stock < quantity:
            raise ValueError(
                f"Insufficient stock for {product.name}. "
                f"Available: {product.stock}, "
                f"Requested: {quantity}"
            )

    # Stock কমাবে
    for product_id, quantity in quantities.items():
        product = product_map[product_id]
        product.stock -= quantity
        product.save(update_fields=["stock"])

    # Locked Product objects দিয়ে order items তৈরি করবে
    return [
        {
            **item,
            "product": product_map[item["product"].id]
        }
        for item in order_items_data
    ]


def coupon_already_used(coupon, email):
    if not coupon.one_time_per_user:
        return False

    return Order.objects.filter(
        coupon=coupon,
        customer_email__iexact=email,
        status__in=["pending", "processing", "shipped", "delivered"]
    ).exists()


def send_order_email(order, event):
    subjects = {
        "created": "Your Order Has Been Placed",
        "shipped": "Your Order Has Been Shipped",
        "delivered": "Your Order Has Been Delivered",
        "cancelled": "Your Order Has Been Cancelled",
    }

    messages = {
        "created": "Thank you! Your order has been placed successfully.",
        "shipped": "Good news! Your order has been shipped.",
        "delivered": "Your order has been delivered successfully.",
        "cancelled": "Your order has been cancelled.",
    }

    subject = subjects.get(event)
    message = messages.get(event)

    if subject and message:
        send_mail(
            subject,
            (
                f"Hello {order.customer_name},\n\n"
                f"{message}\n\n"
                f"Order ID: {order.id}\n"
                f"Tracking ID: {order.tracking_id}\n"
                f"Amount: {order.amount} {order.currency.upper()}\n"
                f"Payment Method: {order.payment_method.upper()}\n"
                f"Order Status: {order.status.upper()}\n\n"
                "Please keep your Tracking ID safe to track your order.\n\n"
                "Thank you for shopping with us."
            ),
            settings.DEFAULT_FROM_EMAIL,
            [order.customer_email],
            fail_silently=True
        )


@csrf_exempt
def stripe_webhook(request):
    payload = request.body
    sig_header = request.META.get("HTTP_STRIPE_SIGNATURE")
    endpoint_secret = settings.STRIPE_WEBHOOK_SECRET

    try:
        event = stripe.Webhook.construct_event(
            payload,
            sig_header,
            endpoint_secret
        )
    except (ValueError, stripe.error.SignatureVerificationError):
        return HttpResponse(status=400)

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]

        if session.payment_status == "paid":
            session_data = session.to_dict()
            cart_code = session_data.get(
                "metadata", {}
            ).get("cart_code")

            if cart_code:
                try:
                    fulfil_checkout(session_data, cart_code)
                except Exception:
                    # Return 500 so Stripe can retry the webhook.
                    logger.exception("Stripe webhook fulfil_checkout failed")
                    return HttpResponse(status=500)

    return HttpResponse(status=200)


def fulfil_checkout(session, cart_code):
    metadata = session.get("metadata", {})
    checkout_id = session["id"]

    existing_order = Order.objects.filter(
        stripe_checkout_id=checkout_id
    ).first()

    if existing_order:
        return existing_order

    # Fetch the actual purchased line items from Stripe.
    stripe_line_items = stripe.checkout.Session.list_line_items(
        checkout_id,
        limit=100,
        expand=["data.price.product"]
    )

    order_items_data = []

    for line in stripe_line_items.data:
        stripe_product = line.price.product

        if isinstance(stripe_product, str):
            stripe_product = stripe.Product.retrieve(stripe_product)

        if hasattr(stripe_product, "to_dict"):
            stripe_product = stripe_product.to_dict()

        product_metadata = stripe_product.get("metadata", {})
        product_id = product_metadata.get("product_id")

        if not product_id:
            raise ValueError(
                "Product ID missing from Stripe product metadata."
            )

        product = Product.objects.filter(
            pk=int(product_id)
        ).first()

        if not product:
            raise ValueError(
                f"Product {product_id} does not exist."
            )

        if line.price.unit_amount is None:
            raise ValueError("Stripe unit price is missing.")

        unit_price = (
            Decimal(str(line.price.unit_amount))
            / Decimal("100")
        )

        order_items_data.append({
            "product": product,
            "quantity": line.quantity,
            "unit_price": unit_price,
        })

    if not order_items_data:
        raise ValueError("Stripe checkout contains no products.")

    cart = Cart.objects.filter(
        cart_code=cart_code
    ).first()

    coupon_id = metadata.get("coupon_id")

    try:
        with transaction.atomic():

            coupon = None

            if coupon_id:
                coupon = Coupon.objects.select_for_update().filter(
                    id=coupon_id
                ).first()

            # Deduct stock only once, inside the order transaction
            order_items_data = deduct_order_stock(order_items_data)

            order = Order.objects.create(
                stripe_checkout_id=checkout_id,
                amount=(
                    Decimal(str(session["amount_total"]))
                    / Decimal("100")
                ),
                subtotal=Decimal(
                    metadata.get("subtotal", "0.00")
                ),
                discount_amount=Decimal(
                    metadata.get("discount_amount", "0.00")
                ),
                delivery_charge=Decimal(
                    metadata.get("delivery_charge", "0.00")
                ),
                delivery_area=metadata.get(
                    "delivery_area", "dhaka"
                ),
                coupon=coupon,
                currency=session.get("currency", "bdt").lower(),
                customer_name=metadata.get("customer_name", ""),
                customer_email=metadata.get("customer_email", ""),
                customer_phone=metadata.get("customer_phone", ""),
                shipping_address=metadata.get("shipping_address", ""),
                payment_method="stripe",
                status="processing",
            )

            create_order_items_with_discount(
                order,
                order_items_data,
                Decimal(
                    metadata.get("discount_amount", "0.00")
                )
            )

            if coupon:
                coupon.used_count += 1
                coupon.save(update_fields=["used_count"])

            # Clear cart only if its contents still match
            # the purchased Stripe line items.
            if cart:
                current_items = list(
                    cart.cartitems.values_list(
                        "product_id", "quantity"
                    )
                )

                purchased_items = sorted(
                    (
                        item["product"].id,
                        item["quantity"]
                    )
                    for item in order_items_data
                )

                if sorted(current_items) == purchased_items:
                    cart.cartitems.all().delete()

    except IntegrityError:
        # A concurrent duplicate webhook may have created the order.
        existing_order = Order.objects.filter(
            stripe_checkout_id=checkout_id
        ).first()

        if existing_order:
            return existing_order

        raise

    send_order_email(order, "created")

    return order



def create_order_items_with_discount(order, items, total_discount):
    """
    items format:
    [
        {
            "product": Product object,
            "quantity": int,
            "unit_price": Decimal
        }
    ]
    """

    total_discount = Decimal(str(total_discount))

    total_subtotal = sum(
        (
            item["unit_price"] * item["quantity"]
            for item in items
        ),
        Decimal("0.00")
    )

    if total_discount < 0 or total_discount > total_subtotal:
        raise ValueError("Invalid discount allocation.")

    remaining_discount = total_discount
    created_items = []

    for index, item in enumerate(items):
        line_total = (
            item["unit_price"] * item["quantity"]
        )

        if index == len(items) - 1:
            item_discount = remaining_discount
        elif total_subtotal > 0:
            item_discount = (
                total_discount * line_total / total_subtotal
            ).quantize(Decimal("0.01"))

            item_discount = min(
                item_discount,
                remaining_discount
            )
        else:
            item_discount = Decimal("0.00")

        remaining_discount -= item_discount

        created_items.append(
            OrderItem.objects.create(
                order=order,
                product=item["product"],
                quantity=item["quantity"],
                unit_price=item["unit_price"],
                discount_amount=item_discount
            )
        )

    return created_items


class RegisterView(APIView):

    def post(self, request):
        username = request.data.get('username', '').strip()
        email = request.data.get('email', '').strip().lower()
        password = request.data.get('password', '')
        first_name = request.data.get('first_name', '')
        last_name = request.data.get('last_name', '')

        if not username or not email or not password:
            return Response(
                {"message": "Username, email and password are required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if User.objects.filter(username=username).exists():
            return Response(
                {"message": "Username already exists."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if User.objects.filter(email__iexact=email).exists():
            return Response(
                {"message": "Email already registered."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            validate_password(password)
        except ValidationError as error:
            return Response(
                {"password": list(error.messages)},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check pending registration conflicts
        pending = PendingRegistration.objects.filter(
            email=email
        ).first()

        username_pending = PendingRegistration.objects.filter(
            username=username
        ).first()

        if username_pending and username_pending.email != email:
            return Response(
                {"message": "Username is already being used for registration."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if pending and pending.username != username:
            return Response(
                {"message": "This email has a pending registration with another username."},
                status=status.HTTP_400_BAD_REQUEST
            )

        otp = str(secrets.randbelow(900000) + 100000)

        if pending:
            pending.username = username
            pending.first_name = first_name
            pending.last_name = last_name
            pending.password_hash = make_password(password)
            pending.otp_hash = make_password(otp)
            pending.expires_at = timezone.now() + timedelta(minutes=5)
            pending.attempts = 0
            pending.last_sent_at = timezone.now()
            pending.save()
        else:
            pending = PendingRegistration.objects.create(
                username=username,
                email=email,
                first_name=first_name,
                last_name=last_name,
                password_hash=make_password(password),
                otp_hash=make_password(otp),
                expires_at=timezone.now() + timedelta(minutes=5),
            )

        try:
            send_mail(
                subject="Your Ecommerce Registration OTP",
                message=(
                    f"Your OTP is: {otp}\n\n"
                    "This OTP will expire in 5 minutes."
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email],
                fail_silently=False,
            )
        except Exception:
            return Response(
                {"message": "Unable to send OTP. Please try again."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        return Response(
            {"message": "OTP sent successfully. Please verify your email."},
            status=status.HTTP_200_OK
        )


class VerifyRegistrationOTPView(APIView):

    def post(self, request):
        email = request.data.get('email', '').strip().lower()
        otp = str(request.data.get('otp', '')).strip()

        if not email or not otp:
            return Response(
                {"message": "Email and OTP are required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        pending = PendingRegistration.objects.filter(
            email=email
        ).first()

        if not pending:
            return Response(
                {"message": "Registration request not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        if pending.expires_at <= timezone.now():
            pending.delete()
            return Response(
                {"message": "OTP expired. Please register again."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if pending.attempts >= 5:
            pending.delete()
            return Response(
                {"message": "Too many incorrect attempts. Please register again."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not check_password(otp, pending.otp_hash):
            pending.attempts += 1
            pending.save(update_fields=['attempts'])

            return Response(
                {"message": "Invalid OTP."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            with transaction.atomic():
                user = User.objects.create(
                    username=pending.username,
                    email=pending.email,
                    first_name=pending.first_name,
                    last_name=pending.last_name,
                    password=pending.password_hash,
                )

                token, created = Token.objects.get_or_create(user=user)

                user_data = UserSerializer(user).data

                pending.delete()

        except IntegrityError:
            return Response(
                {"message": "Username or email already exists."},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            {
                "message": "Email verified and registration successful.",
                "user": user_data,
                "token": token.key,
            },
            status=status.HTTP_201_CREATED
        )


class ResendRegistrationOTPView(APIView):

    def post(self, request):
        email = request.data.get('email', '').strip().lower()

        if not email:
            return Response(
                {"message": "Email is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        pending = PendingRegistration.objects.filter(
            email=email
        ).first()

        if not pending:
            return Response(
                {"message": "Registration request not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        if (timezone.now() - pending.last_sent_at).total_seconds() < 60:
            return Response(
                {"message": "Please wait 60 seconds before requesting another OTP."},
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )

        otp = str(secrets.randbelow(900000) + 100000)

        pending.otp_hash = make_password(otp)
        pending.expires_at = timezone.now() + timedelta(minutes=5)
        pending.attempts = 0
        pending.last_sent_at = timezone.now()
        pending.save()

        try:
            send_mail(
                subject="Your New Ecommerce Registration OTP",
                message=f"Your new OTP is: {otp}\n\nThis OTP will expire in 5 minutes.",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email],
                fail_silently=False,
            )
        except Exception:
            return Response(
                {"message": "Unable to send OTP. Please try again."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        return Response(
            {"message": "A new OTP has been sent."},
            status=status.HTTP_200_OK
        )



class ForgotPasswordView(APIView):

    def post(self, request):
        email = request.data.get('email', '').strip().lower()

        if not email:
            return Response(
                {"message": "Email is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        user = User.objects.filter(email__iexact=email).first()

        # Do not reveal whether an email is registered
        if not user:
            return Response(
                {"message": "If this email is registered, an OTP will be sent."},
                status=status.HTTP_200_OK
            )

        reset_otp, created = PasswordResetOTP.objects.get_or_create(
            user=user,
            defaults={
                'otp_hash': '',
                'expires_at': timezone.now(),
            }
        )

        # 60-second resend cooldown
        if not created and (
            timezone.now() - reset_otp.last_sent_at
        ).total_seconds() < 60:
            return Response(
                {"message": "Please wait 60 seconds before requesting another OTP."},
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )

        otp = str(secrets.randbelow(900000) + 100000)

        reset_otp.otp_hash = make_password(otp)
        reset_otp.expires_at = timezone.now() + timedelta(minutes=5)
        reset_otp.attempts = 0
        reset_otp.verified_at = None
        reset_otp.reset_token_hash = ''
        reset_otp.last_sent_at = timezone.now()
        reset_otp.save()

        try:
            send_mail(
                subject="Ecommerce Password Reset OTP",
                message=(
                    f"Your password reset OTP is: {otp}\n\n"
                    "This OTP will expire in 5 minutes."
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )
        except Exception:
            return Response(
                {"message": "Unable to send OTP. Please try again later."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        return Response(
            {"message": "If this email is registered, an OTP will be sent."},
            status=status.HTTP_200_OK
        )


class VerifyResetOTPView(APIView):

    def post(self, request):
        email = request.data.get('email', '').strip().lower()
        otp = str(request.data.get('otp', '')).strip()

        if not email or not otp:
            return Response(
                {"message": "Email and OTP are required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        reset_otp = PasswordResetOTP.objects.filter(
            user__email__iexact=email
        ).select_related('user').first()

        if not reset_otp:
            return Response(
                {"message": "Invalid or expired OTP."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if reset_otp.verified_at:
            return Response(
                {"message": "OTP has already been verified."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if reset_otp.expires_at <= timezone.now():
            reset_otp.delete()
            return Response(
                {"message": "OTP expired. Please request a new OTP."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if reset_otp.attempts >= 5:
            reset_otp.delete()
            return Response(
                {"message": "Too many incorrect attempts. Request a new OTP."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not check_password(otp, reset_otp.otp_hash):
            reset_otp.attempts += 1
            reset_otp.save(update_fields=['attempts'])

            return Response(
                {"message": "Invalid OTP."},
                status=status.HTTP_400_BAD_REQUEST
            )

        reset_token = secrets.token_urlsafe(32)

        reset_otp.verified_at = timezone.now()
        reset_otp.expires_at = timezone.now() + timedelta(minutes=10)
        reset_otp.reset_token_hash = make_password(reset_token)
        reset_otp.save()

        return Response(
            {
                "message": "OTP verified successfully.",
                "reset_token": reset_token
            },
            status=status.HTTP_200_OK
        )


class ResetPasswordView(APIView):

    def post(self, request):
        email = request.data.get('email', '').strip().lower()
        reset_token = request.data.get('reset_token', '')
        new_password = request.data.get('new_password', '')

        if not email or not reset_token or not new_password:
            return Response(
                {"message": "Email, reset token and new password are required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        reset_otp = PasswordResetOTP.objects.filter(
            user__email__iexact=email
        ).select_related('user').first()

        if not reset_otp or not reset_otp.verified_at:
            return Response(
                {"message": "Please verify your OTP first."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if reset_otp.expires_at <= timezone.now():
            reset_otp.delete()
            return Response(
                {"message": "Reset session expired. Please start again."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not check_password(
            reset_token,
            reset_otp.reset_token_hash
        ):
            return Response(
                {"message": "Invalid reset token."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            validate_password(new_password, user=reset_otp.user)
        except ValidationError as error:
            return Response(
                {"new_password": list(error.messages)},
                status=status.HTTP_400_BAD_REQUEST
            )

        user = reset_otp.user
        user.set_password(new_password)
        user.save(update_fields=['password'])

        # Invalidate the reset token and existing login token
        reset_otp.delete()
        Token.objects.filter(user=user).delete()

        return Response(
            {"message": "Password reset successfully. Please login again."},
            status=status.HTTP_200_OK
        )



class LoginView(ObtainAuthToken):
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        return response


class UserProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)

class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        request.user.auth_token.delete()

        return Response({
            'message': 'Successfully logged out.'
        }, status=status.HTTP_200_OK)



class OrderHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        orders = Order.objects.filter(
            customer_email__iexact=request.user.email
        ).prefetch_related(
            "items__product"
        ).order_by("-created_at")

        serializer = OrderSerializer(orders, many=True)
        return Response(serializer.data)
    


class CustomerOrderDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        order = get_object_or_404(
            Order.objects.prefetch_related("items__product"),
            pk=pk,
            customer_email__iexact=request.user.email
        )

        serializer = OrderSerializer(order)
        return Response(serializer.data)


class WishlistListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        wishlist = Wishlist.objects.filter(
            user=request.user
        )

        serializer = WishlistSerializer(
            wishlist,
            many=True
        )

        return Response(serializer.data)


class UserProfileUpdateView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def patch(self, request):
        serializer = UserSerializer(
            request.user,
            data=request.data,
            partial=True,
            context={'request': request}
        )

        if serializer.is_valid():
            serializer.save()

            return Response({
                'message': 'Profile updated successfully!',
                'user': UserSerializer(
                    request.user,
                    context={'request': request}
                ).data
            }, status=200)

        return Response(serializer.errors, status=400)

class CustomerReviewsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        reviews = Review.objects.filter(
            user=request.user
        ).order_by('-created')

        serializer = ReviewSerializer(reviews, many=True)

        return Response(serializer.data)



class StaffOrderListView(APIView):
    permission_classes = [IsStaffOrSuperAdmin]

    def get(self, request):
        if not request.user.is_superuser:
            app_label = Order._meta.app_label
            if not request.user.has_perm(f"{app_label}.view_order"):
                return Response(
                    {"error": "You do not have permission to view orders."},
                    status=status.HTTP_403_FORBIDDEN
                )

        orders = Order.objects.all().order_by("-created_at")
        serializer = OrderSerializer(orders, many=True)

        return Response(serializer.data)



class StaffOrderDetailView(APIView):
    permission_classes = [IsStaffOrSuperAdmin]

    def get(self, request, pk):
        if not request.user.is_superuser:
            app_label = Order._meta.app_label

            if not request.user.has_perm(f"{app_label}.view_order"):
                return Response(
                    {"error": "You do not have permission to view orders."},
                    status=status.HTTP_403_FORBIDDEN
                )

        order = get_object_or_404(Order, pk=pk)
        serializer = OrderSerializer(order)

        return Response(serializer.data)




class StaffOrderStatusUpdateView(APIView):
    permission_classes = [IsStaffOrSuperAdmin]

    def patch(self, request, pk):
        if not request.user.is_superuser:
            app_label = Order._meta.app_label
            if not request.user.has_perm(f"{app_label}.change_order"):
                return Response(
                    {"error": "You do not have permission to update orders."},
                    status=403
                )

        order = get_object_or_404(Order, pk=pk)
        new_status = request.data.get("status")

        # Cancel: Staff/Admin can cancel any pending payment method.
        if new_status == "cancelled":
            if order.status != "pending":
                return Response(
                    {"error": "Only pending orders can be cancelled."},
                    status=400
                )

            order.status = "cancelled"
            order.save(update_fields=["status"])
            send_order_email(order, "cancelled")

            return Response({
                "message": "Order cancelled successfully.",
                "data": OrderSerializer(order).data
            })

        # Normal order status flow
        allowed_transitions = {
            "pending": ["processing"],
            "processing": ["shipped"],
            "shipped": ["delivered"],
        }

        if new_status not in allowed_transitions.get(order.status, []):
            return Response(
                {
                    "error": f"Cannot change order from {order.status} to {new_status}."
                },
                status=400
            )

        order.status = new_status
        order.save(update_fields=["status"])

        if new_status == "shipped":
            send_order_email(order, "shipped")
        elif new_status == "delivered":
            send_order_email(order, "delivered")

        return Response({
            "message": "Order status updated successfully.",
            "data": OrderSerializer(order).data
        })



@api_view(["POST"])
@permission_classes([IsAuthenticated])
def customer_cancel_order(request, pk):
    order = get_object_or_404(Order, pk=pk)

    # Verify order ownership using logged-in user's email
    if not request.user.email or order.customer_email.lower() != request.user.email.lower():
        return Response(
            {"error": "You do not have permission to cancel this order."},
            status=403
        )

    # Customer can cancel COD orders only
    if order.payment_method != "cod":
        return Response(
            {"error": "You can only cancel Cash on Delivery orders."},
            status=400
        )

    if order.status != "pending":
        return Response(
            {"error": "Only pending orders can be cancelled."},
            status=400
        )

    order.status = "cancelled"
    order.save(update_fields=["status"])

    send_order_email(order, "cancelled")

    return Response({
        "message": "Your order has been cancelled successfully.",
        "order_id": order.id,
        "tracking_id": order.tracking_id,
        "status": order.status
    })



class AdminDashboardOverviewView(APIView):
    permission_classes = [IsStaffOrSuperAdmin]

    def get(self, request):
        # Staff must have the required read permissions
        if not request.user.is_superuser:
            required_permissions = [
                "apiApp.view_product",
                "apiApp.view_category",
                "apiApp.view_order",
                "apiApp.view_review",
            ]

            if not request.user.has_perms(required_permissions):
                return Response(
                    {"error": "Dashboard permissions are incomplete."},
                    status=status.HTTP_403_FORBIDDEN
                )

        total_products = Product.objects.count()
        total_categories = Category.objects.count()
        total_orders = Order.objects.count()

        total_customers = User.objects.filter(
            is_staff=False,
            is_superuser=False
        ).count()

        completed_revenue = Order.objects.filter(
            status="completed"
        ).aggregate(total=Sum("amount"))["total"] or 0

        pending_orders = Order.objects.filter(
            status="pending"
        ).count()

        low_stock_products = Product.objects.filter(stock__lte=5)

        recent_orders = Order.objects.order_by("-created_at")[:5]

        return Response({
            "total_products": total_products,
            "total_categories": total_categories,
            "total_orders": total_orders,
            "total_customers": total_customers,
            "total_revenue": completed_revenue,
            "pending_orders": pending_orders,
            "low_stock_count": low_stock_products.count(),
            "low_stock_products": AdminProductSerializer(
                low_stock_products,
                many=True
            ).data,
            "recent_orders": OrderSerializer(
                recent_orders,
                many=True
            ).data,
        })


class AdminLowStockProductsView(APIView):
    permission_classes = [IsStaffOrSuperAdmin]

    def get(self, request):
        products = Product.objects.filter(
            stock__lte=5
        ).order_by("stock")

        serializer = AdminProductSerializer(products, many=True)

        return Response(serializer.data)



class AdminProductListCreateView(APIView):
    permission_classes = [IsSuperAdmin]

    def get(self, request):
        products = Product.objects.all().order_by("-id")
        serializer = AdminProductSerializer(products, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = AdminProductSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save()
            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


class AdminProductDetailView(APIView):
    permission_classes = [IsSuperAdmin]

    def get_object(self, pk):
        return get_object_or_404(Product, pk=pk)

    def get(self, request, pk):
        product = self.get_object(pk)
        serializer = AdminProductSerializer(product)
        return Response(serializer.data)

    def put(self, request, pk):
        product = self.get_object(pk)
        serializer = AdminProductSerializer(
            product,
            data=request.data
        )

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def patch(self, request, pk):
        product = self.get_object(pk)
        serializer = AdminProductSerializer(
            product,
            data=request.data,
            partial=True
        )

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def delete(self, request, pk):
        product = self.get_object(pk)
        product.delete()

        return Response(
            {"message": "Product deleted successfully."},
            status=status.HTTP_200_OK
        )



class AdminCategoryListCreateView(APIView):
    permission_classes = [IsSuperAdmin]

    def get(self, request):
        categories = Category.objects.all().order_by("-id")
        serializer = AdminCategorySerializer(categories, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = AdminCategorySerializer(data=request.data)

        if serializer.is_valid():
            serializer.save()
            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


class AdminCategoryDetailView(APIView):
    permission_classes = [IsSuperAdmin]

    def get_object(self, pk):
        return get_object_or_404(Category, pk=pk)

    def get(self, request, pk):
        category = self.get_object(pk)
        serializer = AdminCategorySerializer(category)
        return Response(serializer.data)

    def put(self, request, pk):
        category = self.get_object(pk)
        serializer = AdminCategorySerializer(
            category,
            data=request.data
        )

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def patch(self, request, pk):
        category = self.get_object(pk)
        serializer = AdminCategorySerializer(
            category,
            data=request.data,
            partial=True
        )

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def delete(self, request, pk):
        category = self.get_object(pk)
        category.delete()

        return Response(
            {"message": "Category deleted successfully."},
            status=status.HTTP_200_OK
        )


class AdminStaffListCreateView(APIView):
    permission_classes = [IsSuperAdmin]

    def get(self, request):
        staff_users = User.objects.filter(
            is_staff=True,
            is_superuser=False
        ).order_by("-id")

        serializer = StaffManagementSerializer(
            staff_users,
            many=True
        )

        return Response(serializer.data)

    def post(self, request):
        username = request.data.get("username")
        email = request.data.get("email")
        password = request.data.get("password")
        first_name = request.data.get("first_name", "")
        last_name = request.data.get("last_name", "")

        if not username or not email or not password:
            return Response(
                {"error": "Username, email and password are required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if User.objects.filter(username=username).exists():
            return Response(
                {"error": "Username already exists."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if User.objects.filter(email=email).exists():
            return Response(
                {"error": "Email already exists."},
                status=status.HTTP_400_BAD_REQUEST
            )

        staff_group, created = Group.objects.get_or_create(
            name="Staff"
        )

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            is_staff=True
        )

        user.groups.add(staff_group)

        serializer = StaffManagementSerializer(user)

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED
        )


class AdminStaffRoleUpdateView(APIView):
    permission_classes = [IsSuperAdmin]

    def patch(self, request, pk):
        user = get_object_or_404(User, pk=pk)

        if user.is_superuser:
            return Response(
                {"error": "Super Admin role cannot be changed here."},
                status=status.HTTP_403_FORBIDDEN
            )

        role = request.data.get("role")

        if role not in ["staff", "customer"]:
            return Response(
                {"error": "Role must be staff or customer."},
                status=status.HTTP_400_BAD_REQUEST
            )

        staff_group, created = Group.objects.get_or_create(
            name="Staff"
        )

        if role == "staff":
            user.is_staff = True
            user.groups.add(staff_group)
        else:
            user.groups.remove(staff_group)
            user.is_staff = False

        user.save()

        serializer = StaffManagementSerializer(user)

        return Response({
            "message": "User role updated successfully.",
            "data": serializer.data
        })


class AdminReviewListView(APIView):
    permission_classes = [IsStaffOrSuperAdmin]

    def get(self, request):
        if not request.user.is_superuser:
            if not request.user.has_perm("apiApp.view_review"):
                return Response(
                    {"error": "You do not have permission."},
                    status=status.HTTP_403_FORBIDDEN
                )

        reviews = Review.objects.all().order_by("-created")
        serializer = ReviewSerializer(reviews, many=True)

        return Response(serializer.data)


class AdminReviewDeleteView(APIView):
    permission_classes = [IsStaffOrSuperAdmin]

    def delete(self, request, pk):
        if not request.user.is_superuser:
            if not request.user.has_perm("apiApp.delete_review"):
                return Response(
                    {"error": "You do not have permission."},
                    status=status.HTTP_403_FORBIDDEN
                )

        review = get_object_or_404(Review, pk=pk)
        review.delete()

        return Response({
            "message": "Review deleted successfully."
        })



class AdminAnalyticsView(APIView):
    permission_classes = [IsStaffOrSuperAdmin]

    def get(self, request):
        if not request.user.is_superuser:
            required_permissions = [
                "apiApp.view_order",
                "apiApp.view_product",
            ]

            if not request.user.has_perms(required_permissions):
                return Response(
                    {"error": "Analytics permissions are incomplete."},
                    status=status.HTTP_403_FORBIDDEN
                )

        today = timezone.now()
        start_date = today - timedelta(days=365)

        monthly_data = (
            Order.objects.filter(
                created_at__gte=start_date,
                status="completed"
            )
            .annotate(month=TruncMonth("created_at"))
            .values("month")
            .annotate(
                revenue=Sum("amount"),
                total_orders=Count("id")
            )
            .order_by("month")
        )

        monthly_revenue = [
            {
                "month": item["month"].strftime("%Y-%m"),
                "revenue": item["revenue"],
            }
            for item in monthly_data
        ]

        order_status = (
            Order.objects.values("status")
            .annotate(total=Count("id"))
            .order_by("status")
        )

        top_products = (
            OrderItem.objects.filter(order__status="completed")
            .values("product_id", "product__name")
            .annotate(total_sold=Sum("quantity"))
            .order_by("-total_sold")[:5]
        )

        return Response({
            "monthly_revenue": monthly_revenue,
            "order_status": list(order_status),
            "top_products": list(top_products),
        })



@api_view(["GET"])
def get_cart(request, cart_code):
    cart = Cart.objects.filter(cart_code=cart_code).first()

    if not cart:
        return Response(
            {"error": "Cart not found"},
            status=status.HTTP_404_NOT_FOUND
        )

    serializer = CartSerializer(cart)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['GET'])
def product_reviews(request, slug):
    product = Product.objects.get(slug=slug)

    reviews = Review.objects.filter(
        product=product
    ).select_related('user').order_by('-created')

    serializer = ReviewSerializer(reviews, many=True)

    return Response(serializer.data)


@api_view(["POST"])
@permission_classes([AllowAny])
def track_order(request, tracking_id):
    phone_last4 = request.data.get("phone_last4", "")

    if not phone_last4.isdigit() or len(phone_last4) != 4:
        return Response(
            {"error": "Please enter the last 4 digits of your phone number."},
            status=400
        )

    order = get_object_or_404(
        Order,
        tracking_id=tracking_id
    )

    stored_phone = "".join(
        char for char in order.customer_phone if char.isdigit()
    )

    if not stored_phone.endswith(phone_last4):
        return Response(
            {"error": "Tracking ID or phone verification failed."},
            status=400
        )

    return Response({
        "tracking_id": order.tracking_id,
        "order_id": order.id,
        "customer_name": order.customer_name,
        "customer_email": order.customer_email,
        "customer_phone": order.customer_phone,
        "shipping_address": order.shipping_address,
        "amount": order.amount,
        "currency": order.currency,
        "payment_method": order.payment_method,
        "status": order.status,
        "created_at": order.created_at,
    })


@api_view(["POST"])
@permission_classes([AllowAny])
def validate_coupon(request):
    code = (request.data.get("code") or "").strip().upper()
    subtotal = request.data.get("subtotal")
    email = (request.data.get("email") or "").strip()

    if not code or subtotal is None or not email:
        return Response({
            "error": "Coupon code, subtotal and email are required."
        }, status=400)

    try:
        subtotal = Decimal(str(subtotal))

        if not subtotal.is_finite() or subtotal < 0:
            raise InvalidOperation

    except (InvalidOperation, ValueError, TypeError):
        return Response({"error": "Invalid subtotal."}, status=400)

    coupon = Coupon.objects.filter(code__iexact=code).first()

    if not coupon:
        return Response({"error": "Invalid coupon code."}, status=400)

    now = timezone.now()

    if not coupon.is_active:
        return Response({"error": "This coupon is inactive."}, status=400)

    if now < coupon.valid_from:
        return Response({"error": "This coupon is not active yet."}, status=400)

    if coupon.valid_until and now > coupon.valid_until:
        return Response({"error": "This coupon has expired."}, status=400)

    if coupon.usage_limit is not None and coupon.used_count >= coupon.usage_limit:
        return Response({"error": "Coupon usage limit reached."}, status=400)

    if subtotal < coupon.minimum_order_amount:
        return Response({
            "error": f"Minimum order amount is ৳{coupon.minimum_order_amount}."
        }, status=400)

    if coupon_already_used(coupon, email):
        return Response({
            "error": "You have already used this coupon."
        }, status=400)

    if coupon.discount_type == "percentage":
        discount = subtotal * coupon.discount_value / Decimal("100")
    else:
        discount = coupon.discount_value

    if coupon.max_discount is not None:
        discount = min(discount, coupon.max_discount)

    discount = min(discount, subtotal).quantize(Decimal("0.01"))

    return Response({
        "message": "Coupon applied successfully.",
        "coupon_code": coupon.code,
        "discount_type": coupon.discount_type,
        "discount_value": str(coupon.discount_value),
        "discount_amount": str(discount),
        "subtotal": str(subtotal),
        "total_after_discount": str(subtotal - discount),
    })


@api_view(["GET"])
@permission_classes([AllowAny])
def get_delivery_charges(request):
    charges = DeliveryCharge.objects.all().order_by("area")

    data = [
        {
            "area": charge.area,
            "area_name": charge.get_area_display(),
            "charge": str(charge.charge),
        }
        for charge in charges
    ]

    return Response(data)


class AdminOrderCourierUpdateView(APIView):
    permission_classes = [IsSuperAdmin]

    def patch(self, request, pk):
        order = get_object_or_404(Order, pk=pk)

        courier = request.data.get("courier", "")
        tracking_number = request.data.get(
            "courier_tracking_number", ""
        )

        valid_couriers = [
            "pathao",
            "steadfast",
            "redx",
            "sundarban",
            "ecourier",
            "",
        ]

        if courier not in valid_couriers:
            return Response(
                {"error": "Invalid courier."},
                status=status.HTTP_400_BAD_REQUEST
            )

        order.courier = courier
        order.courier_tracking_number = tracking_number
        order.save(
            update_fields=[
                "courier",
                "courier_tracking_number",
            ]
        )

        return Response({
            "message": "Courier information updated successfully.",
            "courier": order.courier,
            "courier_tracking_number": order.courier_tracking_number,
        })


class StaffOrderCommentsView(APIView):
    permission_classes = [IsStaffOrSuperAdmin]

    def get(self, request, pk):
        if not request.user.is_superuser:
            if not request.user.has_perm("apiApp.view_order"):
                return Response(
                    {"error": "Permission denied."},
                    status=status.HTTP_403_FORBIDDEN
                )

        order = get_object_or_404(Order, pk=pk)

        comments = order.comments.select_related(
            "author"
        ).order_by("-created_at")

        serializer = OrderCommentSerializer(
            comments,
            many=True
        )

        return Response(serializer.data)

    def post(self, request, pk):
        if not request.user.is_superuser:
            if not request.user.has_perm("apiApp.view_order"):
                return Response(
                    {"error": "Permission denied."},
                    status=status.HTTP_403_FORBIDDEN
                )

        order = get_object_or_404(Order, pk=pk)

        serializer = OrderCommentSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save(
                order=order,
                author=request.user
            )
            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )
    

class AdminOrderCommentDetailView(APIView):
    permission_classes = [IsSuperAdmin]

    def patch(self, request, pk):
        comment = get_object_or_404(OrderComment, pk=pk)

        serializer = OrderCommentSerializer(
            comment,
            data=request.data,
            partial=True
        )

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def delete(self, request, pk):
        comment = get_object_or_404(OrderComment, pk=pk)
        comment.delete()

        return Response(
            {"message": "Comment deleted successfully."},
            status=status.HTTP_200_OK
        )




class CustomerReturnRequestView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request):
        requests = ReturnRequest.objects.filter(
            customer=request.user
        ).select_related(
            "order",
            "order_item__product"
        ).order_by("-created_at")

        serializer = ReturnRequestSerializer(
            requests,
            many=True
        )

        return Response(serializer.data)

    def post(self, request):
        serializer = ReturnRequestSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        order_item_id = serializer.validated_data[
            "order_item"
        ].id

        quantity = serializer.validated_data["quantity"]

        with transaction.atomic():
            order_item = get_object_or_404(
                OrderItem.objects.select_for_update().select_related(
                    "order"
                ),
                pk=order_item_id
            )

            order = order_item.order

            if (
                order.customer_email.strip().lower()
                != request.user.email.strip().lower()
            ):
                return Response(
                    {
                        "error": (
                            "You are not authorized to request "
                            "a return for this order."
                        )
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

            if order.status != "delivered":
                return Response(
                    {
                        "error": (
                            "Only delivered orders can be returned."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            used_quantity = ReturnRequest.objects.filter(
                order_item=order_item
            ).exclude(
                status__in=["rejected", "cancelled"]
            ).aggregate(
                total=Sum("quantity")
            )["total"] or 0

            if used_quantity + quantity > order_item.quantity:
                return Response(
                    {
                        "error": (
                            "Return quantity exceeds the "
                            "remaining eligible quantity."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            return_request = serializer.save(
                order=order,
                order_item=order_item,
                customer=request.user
            )

        return Response(
            {
                "message": (
                    "Return/Exchange request submitted successfully."
                ),
                "data": ReturnRequestSerializer(
                    return_request
                ).data
            },
            status=status.HTTP_201_CREATED
        )


class StaffReturnRequestListView(APIView):
    permission_classes = [IsStaffOrSuperAdmin]

    def get(self, request):
        # Staff must have view_order permission
        if not request.user.is_superuser and not request.user.has_perm("apiApp.view_order"):
            return Response(
                {"error": "You do not have permission to view return requests."},
                status=status.HTTP_403_FORBIDDEN
            )

        requests = ReturnRequest.objects.select_related(
            "order",
            "order_item__product",
            "customer",
            "inspected_by",
            "processed_by"
        ).order_by("-created_at")

        serializer = ReturnRequestSerializer(
            requests,
            many=True
        )

        return Response(serializer.data)



def has_return_team_access(user, team_name):
    if user.is_superuser:
        return True

    return user.groups.filter(name=team_name).exists()


def staff_can_manage_returns(user):
    if user.is_superuser:
        return True

    return (
        user.groups.filter(name="Staff").exists()
        and user.has_perm("apiApp.change_order")
    )


def return_error(message, code=status.HTTP_400_BAD_REQUEST):
    return Response(
        {"error": message},
        status=code
    )


def get_return_request(pk):
    return get_object_or_404(
        ReturnRequest.objects.select_related(
            "order",
            "order_item__product",
            "customer",
            "replacement_product",
        ),
        pk=pk
    )



class StaffReturnShippingView(APIView):
    permission_classes = [IsStaffOrSuperAdmin]

    def post(self, request, pk):
        if not staff_can_manage_returns(request.user):
            return return_error(
                "You do not have permission.",
                status.HTTP_403_FORBIDDEN
            )

        return_request = get_return_request(pk)

        if return_request.status not in ["requested", "return_shipped"]:
            return return_error("Invalid request status.")

        courier = request.data.get("return_courier", "").strip()
        tracking = request.data.get(
            "return_tracking_number", ""
        ).strip()

        if not courier or not tracking:
            return return_error(
                "Courier and tracking number are required."
            )

        return_request.return_courier = courier
        return_request.return_tracking_number = tracking
        return_request.status = "return_shipped"

        return_request.save(update_fields=[
            "return_courier",
            "return_tracking_number",
            "status",
            "updated_at",
        ])

        return Response({
            "message": "Return shipping information saved.",
            "data": ReturnRequestSerializer(return_request).data
        })


class StaffReturnReceiveView(APIView):
    permission_classes = [IsStaffOrSuperAdmin]

    def post(self, request, pk):
        if not staff_can_manage_returns(request.user):
            return return_error(
                "You do not have permission.",
                status.HTTP_403_FORBIDDEN
            )

        return_request = get_return_request(pk)

        if return_request.status not in [
            "requested",
            "return_shipped"
        ]:
            return return_error("This request cannot be marked as received.")

        return_request.status = "received"
        return_request.save(update_fields=[
            "status",
            "updated_at",
        ])

        return Response({
            "message": "Returned parcel received successfully.",
            "data": ReturnRequestSerializer(return_request).data
        })


class StaffReturnInspectionView(APIView):
    permission_classes = [IsStaffOrSuperAdmin]

    def post(self, request, pk):
        if not staff_can_manage_returns(request.user):
            return return_error(
                "You do not have permission.",
                status.HTTP_403_FORBIDDEN
            )

        return_request = get_return_request(pk)

        if return_request.status not in [
            "received",
            "inspecting"
        ]:
            return return_error(
                "Parcel must be received before inspection."
            )

        notes = request.data.get("inspection_notes", "").strip()

        if not notes:
            return return_error("Inspection notes are required.")

        return_request.status = "inspecting"
        return_request.inspection_notes = notes
        return_request.inspected_by = request.user
        return_request.inspected_at = timezone.now()

        return_request.save(update_fields=[
            "status",
            "inspection_notes",
            "inspected_by",
            "inspected_at",
            "updated_at",
        ])

        return Response({
            "message": "Inspection information saved.",
            "data": ReturnRequestSerializer(return_request).data
        })


class StaffReturnDecisionView(APIView):
    permission_classes = [IsStaffOrSuperAdmin]

    def post(self, request, pk):
        if not staff_can_manage_returns(request.user):
            return return_error(
                "You do not have permission.",
                status.HTTP_403_FORBIDDEN
            )

        return_request = get_return_request(pk)

        if return_request.status != "inspecting":
            return return_error(
                "Complete inspection before making a decision."
            )

        decision = request.data.get(
            "decision", ""
        ).lower().strip()

        if decision not in ["approved", "rejected"]:
            return return_error(
                "Decision must be approved or rejected."
            )

        if decision == "rejected":
            reason = request.data.get(
                "rejection_reason", ""
            ).strip()

            if not reason:
                return return_error(
                    "Rejection reason is required."
                )

            return_request.rejection_reason = reason

        else:
            # Approved হলে rejection reason খালি থাকবে
            return_request.rejection_reason = ""

        return_request.status = decision
        return_request.inspected_by = request.user

        if not return_request.inspected_at:
            return_request.inspected_at = timezone.now()

        return_request.save(update_fields=[
            "status",
            "rejection_reason",
            "inspected_by",
            "inspected_at",
            "updated_at",
        ])

        return Response({
            "message": (
                "Return request approved."
                if decision == "approved"
                else "Return request rejected."
            ),
            "data": ReturnRequestSerializer(return_request).data
        })

    

class RefundRequestListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not has_return_team_access(request.user, "Refund Team"):
            return return_error(
                "Refund Team access required.",
                status.HTTP_403_FORBIDDEN
            )

        requests = ReturnRequest.objects.filter(
            request_type="refund",
            status__in=["approved", "processing", "completed"]
        ).select_related(
            "order",
            "order_item__product",
            "customer"
        ).order_by("-created_at")

        return Response(
            ReturnRequestSerializer(requests, many=True).data
        )


class RefundProcessView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        if not has_return_team_access(
            request.user, "Refund Team"
        ):
            return return_error(
                "Refund Team access required.",
                status.HTTP_403_FORBIDDEN
            )

        with transaction.atomic():
            return_request = get_object_or_404(
                ReturnRequest.objects.select_for_update().select_related(
                    "order_item"
                ),
                pk=pk
            )

            if return_request.request_type != "refund":
                return return_error(
                    "This is not a refund request."
                )

            if return_request.status != "approved":
                return return_error(
                    "Only approved refund requests can be processed."
                )

            order_item = return_request.order_item

            if order_item.unit_price is None:
                return return_error(
                    "Original order price is unavailable."
                )

            gross_amount = (
                order_item.unit_price * return_request.quantity
            )

            allocated_discount = (
                order_item.discount_amount
                * return_request.quantity
                / order_item.quantity
            ).quantize(Decimal("0.01"))

            maximum_amount = gross_amount - allocated_discount

            try:
                refund_amount = Decimal(
                    str(request.data.get("refund_amount", ""))
                ).quantize(Decimal("0.01"))

            except (InvalidOperation, ValueError, TypeError):
                return return_error("Invalid refund amount.")

            if not refund_amount.is_finite():
                return return_error("Invalid refund amount.")

            if (
                refund_amount <= 0
                or refund_amount > maximum_amount
            ):
                return return_error(
                    f"Maximum refundable amount is ৳{maximum_amount}."
                )

            refund_method = request.data.get(
                "refund_method", ""
            ).strip()

            allowed_methods = [
                choice[0]
                for choice in ReturnRequest.REFUND_METHOD_CHOICES
            ]

            if refund_method not in allowed_methods:
                return return_error("Invalid refund method.")

            return_request.refund_amount = refund_amount
            return_request.refund_method = refund_method
            return_request.status = "processing"
            return_request.processed_by = request.user

            return_request.save(update_fields=[
                "refund_amount",
                "refund_method",
                "status",
                "processed_by",
                "updated_at",
            ])

        return Response({
            "message": "Refund processing started.",
            "data": ReturnRequestSerializer(
                return_request
            ).data
        })

    
class RefundCompleteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        if not has_return_team_access(request.user, "Refund Team"):
            return return_error(
                "Refund Team access required.",
                status.HTTP_403_FORBIDDEN
            )

        with transaction.atomic():
            return_request = get_object_or_404(
                ReturnRequest.objects.select_for_update()
                .select_related("order_item__product"),
                pk=pk
            )

            if return_request.request_type != "refund":
                return return_error(
                    "This is not a refund request."
                )

            if return_request.status != "processing":
                return return_error(
                    "Refund must be processing before completion."
                )

            reference = request.data.get(
                "refund_reference", ""
            ).strip()

            if (
                return_request.refund_method != "cash"
                and not reference
            ):
                return return_error(
                    "Refund transaction reference is required."
                )

            # Restore stock only once
            if not return_request.stock_restored:
                product = Product.objects.select_for_update().get(
                    pk=return_request.order_item.product_id
                )

                product.stock += return_request.quantity
                product.save(update_fields=["stock"])

                return_request.stock_restored = True

            return_request.refund_reference = reference
            return_request.status = "completed"
            return_request.completed_at = timezone.now()
            return_request.processed_by = request.user

            return_request.save(update_fields=[
                "refund_reference",
                "status",
                "completed_at",
                "processed_by",
                "stock_restored",
                "updated_at",
            ])

        return Response({
            "message": "Refund completed and product stock restored.",
            "data": ReturnRequestSerializer(return_request).data
        })



class ExchangeRequestListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not has_return_team_access(request.user, "Exchange Team"):
            return return_error(
                "Exchange Team access required.",
                status.HTTP_403_FORBIDDEN
            )

        requests = ReturnRequest.objects.filter(
            request_type="exchange",
            status__in=["approved", "processing", "completed"]
        ).select_related(
            "order",
            "order_item__product",
            "customer",
            "replacement_product"
        ).order_by("-created_at")

        return Response(
            ReturnRequestSerializer(requests, many=True).data
        )


class ExchangeProcessView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        if not has_return_team_access(request.user, "Exchange Team"):
            return return_error(
                "Exchange Team access required.",
                status.HTTP_403_FORBIDDEN
            )

        replacement_product_id = request.data.get(
            "replacement_product"
        )

        if not replacement_product_id:
            return return_error(
                "Replacement product is required."
            )

        with transaction.atomic():
            return_request = get_object_or_404(
                ReturnRequest.objects.select_for_update(),
                pk=pk
            )

            if return_request.request_type != "exchange":
                return return_error(
                    "This is not an exchange request."
                )

            if return_request.status != "approved":
                return return_error(
                    "Only approved exchange requests can be processed."
                )

            replacement_product = get_object_or_404(
                Product.objects.select_for_update(),
                pk=replacement_product_id
            )

            if replacement_product.stock < return_request.quantity:
                return return_error(
                    "Not enough replacement product stock."
                )

            return_request.replacement_product = replacement_product
            return_request.status = "processing"
            return_request.processed_by = request.user

            return_request.save(update_fields=[
                "replacement_product",
                "status",
                "processed_by",
                "updated_at",
            ])

        return Response({
            "message": "Exchange processing started.",
            "data": ReturnRequestSerializer(return_request).data
        })


class ExchangeCompleteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        if not has_return_team_access(request.user, "Exchange Team"):
            return return_error(
                "Exchange Team access required.",
                status.HTTP_403_FORBIDDEN
            )

        courier = request.data.get(
            "replacement_courier", ""
        ).strip()

        tracking = request.data.get(
            "replacement_tracking_number", ""
        ).strip()

        if not courier or not tracking:
            return return_error(
                "Replacement courier and tracking number are required."
            )

        with transaction.atomic():
            return_request = get_object_or_404(
                ReturnRequest.objects.select_for_update()
                .select_related("order_item__product"),
                pk=pk
            )

            if return_request.request_type != "exchange":
                return return_error(
                    "This is not an exchange request."
                )

            if return_request.status != "processing":
                return return_error(
                    "Exchange must be processing before completion."
                )

            if not return_request.replacement_product_id:
                return return_error(
                    "Replacement product has not been selected."
                )

            # Lock replacement product
            replacement_product = Product.objects.select_for_update().get(
                pk=return_request.replacement_product_id
            )

            # Check replacement stock
            if replacement_product.stock < return_request.quantity:
                return return_error(
                    "Replacement product stock is no longer sufficient."
                )

            # Restore returned product stock only once
            if not return_request.stock_restored:
                returned_product = Product.objects.select_for_update().get(
                    pk=return_request.order_item.product_id
                )

                returned_product.stock += return_request.quantity
                returned_product.save(update_fields=["stock"])

                return_request.stock_restored = True

            # Deduct replacement product stock
            replacement_product.stock -= return_request.quantity
            replacement_product.save(update_fields=["stock"])

            return_request.replacement_courier = courier
            return_request.replacement_tracking_number = tracking
            return_request.status = "completed"
            return_request.completed_at = timezone.now()
            return_request.processed_by = request.user

            return_request.save(update_fields=[
                "replacement_courier",
                "replacement_tracking_number",
                "status",
                "completed_at",
                "processed_by",
                "stock_restored",
                "updated_at",
            ])

        return Response({
            "message": "Exchange completed and stock updated successfully.",
            "data": ReturnRequestSerializer(return_request).data
        })

class CustomerReturnCancelView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        with transaction.atomic():
            return_request = get_object_or_404(
                ReturnRequest.objects.select_for_update(),
                pk=pk,
                customer=request.user
            )

            if return_request.status != "requested":
                return return_error(
                    "Only newly requested returns can be cancelled."
                )

            return_request.status = "cancelled"
            return_request.save(update_fields=[
                "status",
                "updated_at",
            ])

        return Response({
            "message": "Return request cancelled successfully.",
            "data": ReturnRequestSerializer(return_request).data
        })



