from django.contrib import admin

from .models import CustomUser, House


# Register your models here.

@admin.register(CustomUser)
class CustomUserAdmin(admin.ModelAdmin):
    list_display: tuple[str] = "id", "full_name", "phone_number", "tg_username"
    list_display_links: tuple[str] = list_display
    search_fields: tuple[str] = "__all__",
    ordering: tuple[str] = "created_at",


@admin.register(House)
class HouseAdmin(admin.ModelAdmin):
    list_display: tuple[str] = "id", "owner"
