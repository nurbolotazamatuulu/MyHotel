from django.urls import path

from . import views

urlpatterns = [
    path("inventory/", views.InventoryView.as_view()),
    path("rate-plans/<int:pk>/", views.RatePlanDetailView.as_view()),
]
