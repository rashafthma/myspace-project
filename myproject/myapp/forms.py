from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import LinkVault,StuffFinder,Habit,HabitLog,PersonalInventory

class UserRegisterForm(UserCreationForm):
    email=forms.EmailField()
    class Meta:
        model=User
        fields=['username','email','password1','password2']

class LinkVaultForm(forms.ModelForm):
    class Meta:
        model=LinkVault
        fields=['title',
                'url',
                'resource_type',
                'category',
                'description']

class StuffFinderForm(forms.ModelForm):
    class Meta:
        model=StuffFinder
        fields=['item_name',
                'category',
                'location',
                'image',
                'description']

class HabitForm(forms.ModelForm):
    class Meta:
        model=Habit
        fields=['habit_name',
                'description',
                'frequency',
                'start_date',
                'is_active']
        widgets={
            'start_date': forms.DateInput(attrs={'type': 'date'}),
        }

class HabitLogForm(forms.ModelForm):
    class Meta:
        model=HabitLog
        fields=['is_completed',
                'notes']

class PersonalInventoryForm(forms.ModelForm):
    class Meta:
        model=PersonalInventory
        fields=['product_name',
                'brand',
                'category',
                'description',
                'purchase_date',
                'purchase_price',
                'warranty_expiry',
                'invoice_url']
        widgets={
            'purchase_date': forms.DateInput(attrs={'type': 'date'}),
            'warranty_expiry': forms.DateInput(attrs={'type': 'date'}),
        }