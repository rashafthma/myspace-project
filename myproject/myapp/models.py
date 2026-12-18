from django.db import models
from django.contrib.auth.models import User

# Create your models here.
class LinkVault(models.Model):
    user=models.ForeignKey(User, on_delete=models.CASCADE)
    title=models.CharField(max_length=50)
    url=models.URLField(max_length=200)
    resource_type=models.CharField(max_length=50)
    category=models.CharField(max_length=50)
    description=models.TextField(blank=True, null=True)
    is_favorite=models.BooleanField(default=False)
    created_at=models.DateField(auto_now_add=True)

    def __str__(self):
        return self.title
    

class StuffFinder(models.Model):
    user=models.ForeignKey(User, on_delete=models.CASCADE)
    item_name=models.CharField(max_length=50)
    category=models.CharField(max_length=50)
    location=models.CharField(max_length=50)
    image=models.ImageField(blank=True, null=True, upload_to='stuff_finder/')
    description=models.TextField(blank=True, null=True)
    created_at=models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.item_name
    

class Habit(models.Model):
    user=models.ForeignKey(User, on_delete=models.CASCADE)
    habit_name=models.CharField(max_length=50)
    description=models.TextField(blank=True, null=True)
    frequency=models.CharField(max_length=50)
    start_date=models.DateField()
    is_active=models.BooleanField(default=True)
    created_at=models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.habit_name
    

class HabitLog(models.Model):
    habit=models.ForeignKey(Habit, on_delete=models.CASCADE)
    date=models.DateField(auto_now_add=True)
    is_completed=models.BooleanField(default=False)
    notes=models.TextField(blank=True, null=True)

class PersonalInventory(models.Model):
    user=models.ForeignKey(User, on_delete=models.CASCADE)
    product_name=models.CharField(max_length=50)
    brand=models.CharField(max_length=50, blank=True)
    category=models.CharField(max_length=50)
    description=models.TextField(blank=True, null=True)
    purchase_date=models.DateField()
    purchase_price=models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    warranty_expiry=models.DateField(blank=True, null=True)
    invoice_url=models.URLField(max_length=200, blank=True)
    created_at=models.DateTimeField(auto_now_add=True)

    def __str__(self):
            return self.product_name