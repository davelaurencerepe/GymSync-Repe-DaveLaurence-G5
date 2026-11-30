from django.urls import path
from . import views

app_name = "payments"

urlpatterns = [
    path("", views.payment_list, name="list"),
    path("new/", views.payment_create, name="create"),
    path("walk-in/", views.walkin_create, name="walkin_create"),
    path("<int:pk>/edit/", views.payment_update, name="edit"),
    path("<int:pk>/delete/", views.payment_delete, name="delete"),
    path("mine/", views.my_payments, name="mine"),
    path("plans/", views.plan_list, name="plan_list"),
    path("plans/new/", views.plan_create, name="plan_create"),
    path("plans/<int:pk>/edit/", views.plan_update, name="plan_edit"),
    path("plans/<int:pk>/delete/", views.plan_delete, name="plan_delete"),
]