from django.contrib import admin
from . import models
# Register your models here.

@admin.register(models.Permission)
class PermissionAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "created_at")
    search_fields = ("name",)

@admin.register(models.Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)
    filter_horizontal = ("permissions",)

@admin.register(models.UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "phone_number", "role", "last_login", "created_at")

@admin.register(models.Parent)
class ParentAdmin(admin.ModelAdmin):
    list_display = ("id", "name1", "name2", "email", "phone_number", "user")
    search_fields = ("name1", "name2", "email", "username")

@admin.register(models.Child)
class ChildAdmin(admin.ModelAdmin):
    list_display = ("id", "name1", "name2", "parent", "born_at", "taj_number", "gender", "team")
    search_fields = ("name1", "name2", "taj_number")
    list_filter = ("gender", "team")

@admin.register(models.Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "type", "date", "location")
    search_fields = ("name", "location")
    list_filter = ("type", "date")
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        ("Alapadatok", {"fields": ("name", "type", "description", "date", "location", "image")}),
        ("Időbélyegek", {"fields": ("created_at", "updated_at")}),
    )

@admin.register(models.Leader)
class LeaderAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "rang", "status", "email", "phone_number", "user")
    search_fields = ("name", "email")

@admin.register(models.EventParticipants)
class EventParticipantsAdmin(admin.ModelAdmin):
    list_display = ("id", "event", "parent", "leader", "child", "created_at")
    list_filter = ("event",)

@admin.register(models.Rating)
class RatingAdmin(admin.ModelAdmin):
    list_display = ("id", "leader", "event", "rating", "created_at")
    list_filter = ("rating",)

@admin.register(models.Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "quantity", "quantity_name", "created_at")
    search_fields = ("name",)

@admin.register(models.EventWarehouse)
class EventWarehouseAdmin(admin.ModelAdmin):
    list_display = ("id", "event", "item", "quantity_used")
    list_filter = ("event",)

@admin.register(models.Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ("id", "event", "parent", "registered_child", "status")
    list_filter = ("status", "event")
    search_fields = ("registered_child__name1", "registered_child__name2", "parent__name1", "parent__name2")

@admin.register(models.ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ("id", "created_at", "user", "action", "target_table", "target_id")
    list_filter = ("action", "created_at")
    search_fields = ("action", "description", "target_table")