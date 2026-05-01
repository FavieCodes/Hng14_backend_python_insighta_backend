import uuid
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager

class UserManager(BaseUserManager):
    def create_user(self, github_id, username, **extra):
        user = self.model(github_id=github_id, username=username, **extra)
        user.set_unusable_password()
        user.save()
        return user

class User(AbstractBaseUser):
    ROLE_CHOICES = [('admin', 'Admin'), ('analyst', 'Analyst')]

    id            = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    github_id     = models.CharField(max_length=100, unique=True)
    username      = models.CharField(max_length=150)
    email         = models.EmailField(blank=True)
    avatar_url    = models.URLField(blank=True)
    role          = models.CharField(max_length=20, choices=ROLE_CHOICES, default='analyst')
    is_active     = models.BooleanField(default=True)
    last_login_at = models.DateTimeField(null=True, blank=True)
    created_at    = models.DateTimeField(auto_now_add=True)

    USERNAME_FIELD  = 'github_id'
    REQUIRED_FIELDS = ['username']

    objects = UserManager()

    class Meta:
        db_table = 'users'

    def __str__(self):
        return self.username