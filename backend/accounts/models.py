from django.contrib.auth.models import AbstractUser
from django.contrib.auth.models import UserManager as DjangoUserManager
from django.db import models


class UserManager(DjangoUserManager):
    def create_superuser(self, username=None, email=None, password=None, **extra_fields):
        # Superusers always get the admin role
        extra_fields["role"] = self.model.Role.ADMIN
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Admin"
        TRAVELER = "traveler", "Traveler"

    email = models.EmailField(unique=True)
    role = models.CharField(max_length=16, choices=Role.choices, default=Role.TRAVELER)

    # Log in with email; username stays as a unique display name
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]  # asked for by createsuperuser (email + password are always asked)

    objects = UserManager()

    def save(self, *args, **kwargs):
        # Store emails in lowercase so "Nikhil@Test.com" and "nikhil@test.com" are the same account
        if self.email:
            self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.email} ({self.role})"
