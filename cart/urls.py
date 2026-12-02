from django.urls import path

from . import views

app_name = "cart"

urlpatterns = [
    path("", views.cart_detail, name="detail"),
    path("add/", views.cart_add, name="add"),
    path("update/<int:variant_id>/", views.cart_update, name="update"),
    path("swap/<int:variant_id>/", views.cart_swap, name="swap"),
    path("remove/<int:variant_id>/", views.cart_remove, name="remove"),
    path("drawer/", views.cart_drawer, name="drawer"),
]
