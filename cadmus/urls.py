
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import path
from store import views


urlpatterns = [
    path("admin/", admin.site.urls),

    path("", views.home, name="home"),
    path("shop/", views.shop, name="shop"),
    path("product/<slug:slug>/", views.product_detail, name="product_detail"),
    path("about/", views.about, name="about"),

    path("checkout/", views.checkout, name="checkout"),

    path(
        "order-success/<str:order_number>/",
        views.order_success,
        name="order_success"
    ),

    path("track-order/", views.track_order, name="track_order"),

    path("cart/", views.cart_view, name="cart"),
    path("cart/add/<int:product_id>/", views.add_to_cart, name="add_to_cart"),
    path("cart/update/<int:product_id>/", views.update_cart, name="update_cart"),
    path("cart/remove/<int:product_id>/", views.remove_from_cart, name="remove_from_cart"),
]


if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
