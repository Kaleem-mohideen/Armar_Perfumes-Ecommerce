from django.urls import path

from . import views

app_name = "offers"

urlpatterns = [
    path("", views.combo_list, name="list"),
    path("product/<int:product_id>/", views.product_combos, name="for_product"),
    path("<slug:slug>/add/", views.add_combo, name="add"),
]
