from django.urls import path

from . import views

app_name = "catalog"

urlpatterns = [
    path("", views.product_list, name="product_list"),
    path("category/<slug:category_slug>/", views.product_list, name="category"),
    path("product/<slug:slug>/", views.product_detail, name="product_detail"),
    path("product/<slug:slug>/quick-view/", views.quick_view, name="quick_view"),
    path("product/<slug:slug>/related/", views.related_products, name="related"),
    path("strip/", views.product_strip, name="strip"),
    path("search/suggest/", views.search_suggest, name="search_suggest"),
    path("recently-viewed/", views.recently_viewed, name="recently_viewed"),
    path("scent-finder/", views.scent_finder, name="scent_finder"),
    path("scent-finder/results/", views.scent_finder_results, name="scent_finder_results"),
]
