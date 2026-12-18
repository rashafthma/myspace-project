from django.contrib import admin
from .models import LinkVault,StuffFinder,Habit,HabitLog,PersonalInventory

# Register your models here.
admin.site.register(LinkVault)
admin.site.register(StuffFinder)
admin.site.register(Habit)
admin.site.register(HabitLog)
admin.site.register(PersonalInventory)