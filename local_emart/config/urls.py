from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from shop import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),
    path("register/", views.register, name="register"),
    path("", views.home, name="home"),
    path("product/<int:pk>/", views.product, name="product"),
    path("cart/", views.cart, name="cart"),
    path("cart/<int:pk>/", views.cart_update, name="cart_update"),
    path("checkout/", views.checkout, name="checkout"),
    path("orders/", views.orders, name="orders"),
    path("orders/<int:pk>/pay/", views.pay, name="pay"),
    path("payment/verify/", views.verify, name="verify"),
    path("payment/webhook/", views.webhook, name="webhook"),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
