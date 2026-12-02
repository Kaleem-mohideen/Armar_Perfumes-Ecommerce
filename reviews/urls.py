from django.urls import path

from . import views

app_name = "reviews"

urlpatterns = [
    path("<slug:slug>/", views.review_list, name="list"),
    path("<slug:slug>/submit/", views.submit_review, name="submit"),
    path("<slug:slug>/delete/", views.delete_review, name="delete"),
]
