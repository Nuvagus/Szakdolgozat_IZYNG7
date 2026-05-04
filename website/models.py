from django.db import models
from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

# ===== Helperek =====
class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True)

    class Meta:
        abstract = True

# ===== User és jogosultságok =====
class Permission(models.Model):
    name = models.CharField(max_length=150, unique=True)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "permission"

    def __str__(self):
        return self.name


class Role(models.Model):
    name = models.CharField(max_length=100, unique=True)
    permissions = models.ManyToManyField(Permission, blank=True, related_name="roles")

    class Meta:
        db_table = "role"

    def __str__(self):
        return self.name

class UserProfile(TimeStampedModel):
    ROLE_CHOICES = (
        ("parent", "Szülő"),
        ("leader", "Vezető"),
        ("camp_leader", "Táborvezető"),
    )
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    phone_number = models.CharField(max_length=50, blank=True, null=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="parent")
    last_login = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        db_table = "user_profile"

    def __str__(self):
        return self.user.get_username()

# ===== Core domain =====
class Parent(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="parents")
    username = models.CharField(max_length=150)
    name1 = models.CharField(max_length=100)
    name2 = models.CharField(max_length=100)
    name3 = models.CharField(max_length=100, blank=True, null=True)
    role = models.CharField(max_length=100, blank=True, null=True)
    email = models.EmailField()
    phone_number = models.CharField(max_length=50)

    class Meta:
        db_table = "parent"
        indexes = [
            models.Index(fields=["username"]),
            models.Index(fields=["email"]),
        ]

    def __str__(self):
        return f"{self.name1} {self.name2}"


class Child(TimeStampedModel):
    GENDER_CHOICES = (
        ("male", "Férfi"),
        ("female", "Nő"),
        ("other", "Egyéb / nem kívánja megadni"),
    )

    parent = models.ForeignKey(Parent, on_delete=models.CASCADE, related_name="children")
    name1 = models.CharField(max_length=100)
    name2 = models.CharField(max_length=100)
    name3 = models.CharField(max_length=100, blank=True, null=True)
    born_at = models.DateField()
    born_where = models.CharField(max_length=200)
    address = models.CharField(max_length=250)
    taj_number = models.CharField(max_length=32, unique=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True, null=True)
    team = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        db_table = "child"
        indexes = [models.Index(fields=["parent"])]

    def __str__(self):
        return f"{self.name1} {self.name2}"


class Event(TimeStampedModel):
    name = models.CharField(max_length=150)
    type = models.CharField(max_length=100, blank=True, null=True)
    description = models.TextField()
    date = models.DateTimeField()
    location = models.CharField(max_length=200)
    image = models.ImageField(upload_to='event_images/', blank=True, null=True)

    class Meta:
        db_table = "event"
        indexes = [
            models.Index(fields=["date"]),
            models.Index(fields=["location"]),
        ]

    def __str__(self):
        return f"{self.name} @ {self.location}"


class Leader(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="leaders")
    name = models.CharField(max_length=150)
    rang = models.CharField(max_length=100)
    status = models.CharField(max_length=100)
    email = models.EmailField()
    phone_number = models.CharField(max_length=50)

    class Meta:
        db_table = "leader"

    def __str__(self):
        return self.name


class EventParticipants(TimeStampedModel):
    """Kapcsolótábla az esemény résztvevőiről."""
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="participants")
    parent = models.ForeignKey(Parent, on_delete=models.SET_NULL, null=True, blank=True, related_name="event_participations")
    leader = models.ForeignKey(Leader, on_delete=models.SET_NULL, null=True, blank=True, related_name="event_participations")
    child = models.ForeignKey(Child, on_delete=models.SET_NULL, null=True, blank=True, related_name="event_participations")

    class Meta:
        db_table = "event_participants"
        indexes = [
            models.Index(fields=["event"]),
            models.Index(fields=["parent"]),
            models.Index(fields=["leader"]),
            models.Index(fields=["child"]),
        ]

    def __str__(self):
        return f"EP #{self.id} for Event #{self.event_id}"


class Rating(TimeStampedModel):
    leader = models.ForeignKey(Leader, on_delete=models.CASCADE, related_name="ratings")
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="ratings")
    rating = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    rating_desc = models.TextField(blank=True, null=True)

    class Meta:
        db_table = "rating"
        unique_together = (("leader", "event"),)

    def __str__(self):
        return f"{self.leader} @ {self.event}: {self.rating}"


class Warehouse(TimeStampedModel):
    name = models.CharField(max_length=150)
    quantity = models.IntegerField(default=0)
    quantity_name = models.CharField(max_length=50)

    class Meta:
        db_table = "warehouse"

    def __str__(self):
        return f"{self.name} ({self.quantity} {self.quantity_name})"


class EventWarehouse(models.Model):
    """Many-to-many (Event <-> Warehouse) explicit kapcsoló plusz 'quantity_used' mezővel."""
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="warehouse_usages")
    item = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name="event_usages")
    quantity_used = models.IntegerField(validators=[MinValueValidator(0)])

    class Meta:
        db_table = "event_warehouse"
        unique_together = (("event", "item"),)

    def __str__(self):
        return f"{self.event} used {self.quantity_used} {self.item.quantity_name} {self.item.name}"


class Registration(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Függőben"
        APPROVED = "approved", "Jóváhagyva"
        REJECTED = "rejected", "Elutasítva"
        CANCELED = "canceled", "Lemondva"

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="registrations")
    parent = models.ForeignKey(Parent, on_delete=models.CASCADE, related_name="registrations")
    registered_child = models.ForeignKey(Child, on_delete=models.CASCADE, related_name="registrations")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)

    class Meta:
        db_table = "registration"
        unique_together = (("event", "registered_child"),)
        indexes = [models.Index(fields=["event", "status"])]

    def __str__(self):
        return f"{self.registered_child} -> {self.event} [{self.status}]"


class ActivityLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="activity_logs")
    action = models.CharField(max_length=150)
    description = models.TextField(blank=True, null=True)
    target_table = models.CharField(max_length=100, blank=True, null=True)
    target_id = models.IntegerField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "activity_log"
        indexes = [
            models.Index(fields=["user", "created_at"]),
            models.Index(fields=["target_table", "target_id"]),
        ]

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} - {self.user} - {self.action}"