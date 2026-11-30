from django.contrib import admin
from .models import Enrollment, Plan, TrainingSession

admin.site.register(Enrollment)
admin.site.register(Plan)
admin.site.register(TrainingSession)