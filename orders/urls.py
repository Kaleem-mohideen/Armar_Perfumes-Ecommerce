from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("checkout/", views.checkout, name="checkout"),
    path("track/", views.track_order, name="track"),
    path("history/", views.order_history, name="history"),
    path("<str:number>/access/<str:token>/", views.order_access, name="access"),
    path("<str:number>/thank-you/", views.order_success, name="success"),
    path("<str:number>/", views.order_detail, name="detail"),
]
