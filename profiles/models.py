import uuid
from django.db import models

class Profile(models.Model):
    AGE_GROUP_CHOICES = [
        ('child', 'Child'), ('teenager', 'Teenager'),
        ('adult', 'Adult'), ('senior', 'Senior'),
    ]

    id                  = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name                = models.CharField(max_length=255, unique=True)
    gender              = models.CharField(max_length=10)
    gender_probability  = models.FloatField()
    sample_size         = models.IntegerField(default=0)
    age                 = models.IntegerField()
    age_group           = models.CharField(max_length=20, choices=AGE_GROUP_CHOICES)
    country_id          = models.CharField(max_length=2)
    country_name        = models.CharField(max_length=100, blank=True)
    country_probability = models.FloatField()
    created_at          = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'profiles'
        indexes = [
            models.Index(fields=['gender']),
            models.Index(fields=['age_group']),
            models.Index(fields=['country_id']),
            models.Index(fields=['age']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return self.name