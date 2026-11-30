from django.urls import path
from . import views

app_name = "coaching"

urlpatterns = [
    # Coach
    path("", views.coach_dashboard, name="dashboard"),
    path("members/<int:member_id>/", views.member_detail, name="member_detail"),
    path("plans/", views.plan_list, name="plan_list"),
    path("plans/new/", views.plan_create, name="plan_create"),
    path("plans/<int:pk>/edit/", views.plan_update, name="plan_update"),
    path("plans/<int:pk>/delete/", views.plan_delete, name="plan_delete"),
    path("schedule/", views.schedule_calendar, name="calendar"),
    path("schedule/new/", views.session_create, name="session_create"),
    path("schedule/<int:pk>/edit/", views.session_update, name="session_update"),
    path("schedule/<int:pk>/delete/", views.session_delete, name="session_delete"),
    # Member
    path("my-coach/", views.my_coach, name="my_coach"),
    path("enroll/<int:coach_id>/", views.enroll, name="enroll"),
    path("leave/", views.unenroll, name="unenroll"),
]