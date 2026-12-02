from django.urls import path

from . import views

app_name = "wishlist"

urlpatterns = [
    path("", views.wishlist_detail, name="detail"),
    path("panel/", views.wishlist_panel, name="panel"),
    path("toggle/<int:product_id>/", views.wishlist_toggle, name="toggle"),
]
