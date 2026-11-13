from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ("email", "username", "role", "is_staff")
    ordering = ("email",)
    search_fields = ("email", "username")
    fieldsets = UserAdmin.fieldsets + (("WanderForge", {"fields": ("role",)}),)
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("email", "username", "password1", "password2")}),
    )
