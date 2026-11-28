
from django.urls import path
from . import views


urlpatterns = [
    path('products/search/', views.product_search, name='product_search'),
    path('products/', views.product_list, name='product_list'),
    path('products/<slug:slug>/', views.product_detail, name='product_detail'),

    path('categories/', views.category_list, name='category_list'),
    path('categories/<slug:slug>/', views.category_detail, name='category_detail'),

    path('cart/add/', views.add_to_cart, name='add_to_cart'),
    path('cart/update/', views.update_cart_item, name='update_cart_item'),
    path('cartitems/delete/<int:pk>/', views.delete_cartitem, name='delete_cartitem'),
    path('cart/<str:cart_code>/', views.get_cart, name='get_cart'),

    path('reviews/add/', views.add_review, name='add_review'),
    path('reviews/update/<int:pk>/', views.update_review, name='update_review'),
    path('reviews/delete/<int:pk>/', views.delete_review, name='delete_review'),
    path('products/<slug:slug>/reviews/', views.product_reviews, name='product_reviews'),
    path('my-reviews/', views.CustomerReviewsView.as_view(), name='customer_reviews'),

    path('wishlist/add/', views.add_to_wishlist, name='add_to_wishlist'),
    path('wishlist/', views.WishlistListView.as_view(), name='wishlist_list'),

    path('checkout/', views.create_checkout_session, name='create_checkout_session'),
    path('webhook/stripe/', views.stripe_webhook, name='stripe_webhook'),

    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.LoginView.as_view(), name='login'),
    path('profile/', views.UserProfileView.as_view(), name='profile'),
    path('profile/update/', views.UserProfileUpdateView.as_view(), name='profile_update'),
    path('logout/', views.LogoutView.as_view(), name='logout'),

    path('verify-otp/', views.VerifyRegistrationOTPView.as_view(), name='verify_otp'),
    path('resend-otp/', views.ResendRegistrationOTPView.as_view(), name='resend_otp'),
    path('forgot-password/', views.ForgotPasswordView.as_view(), name='forgot_password'),
    path('verify-reset-otp/', views.VerifyResetOTPView.as_view(), name='verify_reset_otp'),
    path('reset-password/', views.ResetPasswordView.as_view(), name='reset_password'),

    path('orders/', views.OrderHistoryView.as_view(), name='order_history'),
    path('orders/<int:pk>/', views.CustomerOrderDetailView.as_view(), name='customer_order_detail'),
    path('orders/<int:pk>/cancel/', views.customer_cancel_order, name='customer-cancel-order'),
    path('track-order/<str:tracking_id>/', views.track_order, name='track_order'),

    # Admin and Staff Dashboard
    path('dashboard/overview/', views.AdminDashboardOverviewView.as_view(), name='dashboard-overview'),
    path('dashboard/low-stock/', views.AdminLowStockProductsView.as_view(), name='dashboard-low-stock'),
    path('dashboard/analytics/', views.AdminAnalyticsView.as_view(), name='dashboard-analytics'),

    # Admin Product CRUD
    path('admin/products/', views.AdminProductListCreateView.as_view(), name='admin-products'),
    path('admin/products/<int:pk>/', views.AdminProductDetailView.as_view(), name='admin-product-detail'),

    # Admin Category CRUD
    path('admin/categories/', views.AdminCategoryListCreateView.as_view(), name='admin-categories'),
    path('admin/categories/<int:pk>/', views.AdminCategoryDetailView.as_view(), name='admin-category-detail'),

    # Staff Management
    path('admin/staff/', views.AdminStaffListCreateView.as_view(), name='admin-staff'),
    path('admin/staff/<int:pk>/role/', views.AdminStaffRoleUpdateView.as_view(), name='admin-staff-role'),

    # Reviews Management
    path('admin/reviews/', views.AdminReviewListView.as_view(), name='admin-reviews'),
    path('admin/reviews/<int:pk>/', views.AdminReviewDeleteView.as_view(), name='admin-review-delete'),

    # Staff Orders
    path('staff/orders/', views.StaffOrderListView.as_view(), name='staff-orders'),
    path('staff/orders/<int:pk>/', views.StaffOrderDetailView.as_view(), name='staff-order-detail'),
    path('staff/orders/<int:pk>/status/', views.StaffOrderStatusUpdateView.as_view(), name='staff-order-status-update'),

    # Order Courier and Comments
    path('admin/orders/<int:pk>/courier/', views.AdminOrderCourierUpdateView.as_view(), name='admin-order-courier'),
    path('staff/orders/<int:pk>/comments/', views.StaffOrderCommentsView.as_view(), name='staff-order-comments'),
    path('staff/order-comments/<int:pk>/', views.AdminOrderCommentDetailView.as_view(), name='admin-order-comment-detail'),

    # Coupons and Delivery
    path('coupons/validate/', views.validate_coupon, name='validate_coupon'),
    path('delivery-charges/', views.get_delivery_charges, name='get_delivery_charges'),

    # Customer Return APIs
    path('returns/', views.CustomerReturnRequestView.as_view(), name='customer-return-requests'),
    path('returns/<int:pk>/cancel/', views.CustomerReturnCancelView.as_view(), name='customer-return-cancel'),

    # Staff / Admin Return APIs
    path('staff/returns/', views.StaffReturnRequestListView.as_view(), name='staff-return-requests'),
    path('staff/returns/<int:pk>/shipping/', views.StaffReturnShippingView.as_view(), name='staff-return-shipping'),
    path('staff/returns/<int:pk>/receive/', views.StaffReturnReceiveView.as_view(), name='staff-return-receive'),
    path('staff/returns/<int:pk>/inspect/', views.StaffReturnInspectionView.as_view(), name='staff-return-inspection'),
    path('staff/returns/<int:pk>/decision/', views.StaffReturnDecisionView.as_view(), name='staff-return-decision'),

    # Refund Team APIs
    path('refund/requests/', views.RefundRequestListView.as_view(), name='refund-request-list'),
    path('refund/requests/<int:pk>/process/', views.RefundProcessView.as_view(), name='refund-process'),
    path('refund/requests/<int:pk>/complete/', views.RefundCompleteView.as_view(), name='refund-complete'),

    # Exchange Team APIs
    path('exchange/requests/', views.ExchangeRequestListView.as_view(), name='exchange-request-list'),
    path('exchange/requests/<int:pk>/process/', views.ExchangeProcessView.as_view(), name='exchange-process'),
    path('exchange/requests/<int:pk>/complete/', views.ExchangeCompleteView.as_view(), name='exchange-complete'),
]
