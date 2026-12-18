import logging
import os

import cloudinary.exceptions
from django.conf import settings
from django.contrib.auth import authenticate, login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.db import DataError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme

from .forms import (
    HabitForm,
    HabitLogForm,
    LinkVaultForm,
    PersonalInventoryForm,
    StuffFinderForm,
    UserRegisterForm,
)
from .models import Habit, HabitLog, LinkVault, PersonalInventory, StuffFinder

logger = logging.getLogger(__name__)


def _truncate_upload_filename(uploaded_file, max_stem_length=45):
    """Shorten overly long filenames so Cloudinary public_id fits ImageField max_length."""
    stem, ext = os.path.splitext(uploaded_file.name or 'image')
    ext = ext[:10]
    if len(stem) > max_stem_length:
        uploaded_file.name = f'{stem[:max_stem_length]}{ext}'


def _save_stufffinder_form(form, request, commit_user=None):
    """Validate Cloudinary availability and persist a StuffFinder form safely."""
    uploaded_image = request.FILES.get('image')
    if (
        uploaded_image
        and settings.IS_VERCEL
        and not settings.CLOUDINARY_CONFIGURED
    ):
        form.add_error(
            'image',
            'Image uploads are unavailable because Cloudinary is not configured.',
        )
        return False

    if uploaded_image:
        _truncate_upload_filename(uploaded_image)

    try:
        item = form.save(commit=False)
        if commit_user is not None:
            item.user = commit_user
        item.save()
    except (cloudinary.exceptions.Error, DataError, OSError, ValueError):
        logger.exception('Failed to save StuffFinder item')
        form.add_error(
            'image',
            'Could not upload image. Please check Cloudinary configuration or try another image.',
        )
        return False
    return True


# Create your views here.
def Home(request):
    return render(request, 'home.html')

def Register(request):
    form = UserRegisterForm(request.POST) if request.method == 'POST' else UserRegisterForm()
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect('dashboard')
    return render(request, 'register.html', {'form': form})

def Login(request):
    next_url = request.POST.get('next') or request.GET.get('next') or ''
    context = {'next': next_url}
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        context['username'] = username

        user = authenticate(
            request,
            username=username,
            password=password,
        )

        if user is not None:
            login(request, user)
            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)
            return redirect('dashboard')
        context['error'] = 'Invalid username or password.'
    return render(request, 'login.html', context)

@login_required
def Logout(request):
    auth_logout(request)
    return redirect('login')

@login_required
def Dashboard(request):
    return render(request,'dashboard.html')

# # # # # # LinkVault

@login_required
def LinkVault_list_view(request):
    links=LinkVault.objects.filter(user=request.user)
    return render(request,'linkvault_list.html',{"links":links})

@login_required
def LinkVault_Create(request):
    if request.method=='POST':
        form=LinkVaultForm(request.POST)
        if form.is_valid():
            link=form.save(commit=False)
            link.user=request.user
            link.save()
            return redirect('linkvault_list')
    else:
            form=LinkVaultForm()
    return render(request,'linkvault_form.html',{"form":form})

@login_required
def LinkVault_Update(request, pk):
    link=get_object_or_404(LinkVault,
                           pk=pk,
                           user=request.user)
    if request.method=='POST':
        form=LinkVaultForm(request.POST, instance=link)
        if form.is_valid():
            form.save()
            return redirect('linkvault_list')
    else:
            form=LinkVaultForm(instance=link)
    return render(request,'linkvault_form.html',{"form":form})

@login_required
def LinkVault_Delete(request, pk):
    link=get_object_or_404(LinkVault, pk=pk, user=request.user)
    if request.method=='POST':
        link.delete()
        return redirect('linkvault_list')
    return render(request, 'delete_confirm.html',{'object':link,'cancel_url':'linkvault_list'})


# # # # # # StuffFinder

@login_required
def StuffFinder_list_view(request):
    items=StuffFinder.objects.filter(user=request.user)
    return render(request,'stufffinder_list.html',{'items':items})

@login_required
def StuffFinder_Create(request):
    if request.method=='POST':
        form=StuffFinderForm(request.POST, request.FILES)
        if form.is_valid() and _save_stufffinder_form(form, request, commit_user=request.user):
            return redirect('stufffinder_list')
    else:
        form=StuffFinderForm()
    return render(request,'stufffinder_form.html',{'form':form})

@login_required
def StuffFinder_Update(request,pk):
    item=get_object_or_404(StuffFinder,pk=pk,user=request.user)
    if request.method=='POST':
        form=StuffFinderForm(request.POST,request.FILES,instance=item)
        if form.is_valid() and _save_stufffinder_form(form, request):
            return redirect('stufffinder_list')
    else:
        form=StuffFinderForm(instance=item)
    return render(request,'stufffinder_form.html',{'form':form})

@login_required
def StuffFinder_Delete(request,pk):
    item=get_object_or_404(StuffFinder,pk=pk,user=request.user)
    if request.method=='POST':
        item.delete()
        return redirect('stufffinder_list')
    return render(request,'delete_confirm.html',{'object':item,'cancel_url':'stufffinder_list'})


# # # # # # HabitTracker


@login_required
def Habit_list_view(request):
    habits=Habit.objects.filter(user=request.user)
    today=timezone.localdate()
    completed_habit_ids=set(
        HabitLog.objects.filter(
            habit__user=request.user,
            date=today,
            is_completed=True,
        ).values_list('habit_id', flat=True)
    )
    return render(
        request,
        'habit_list.html',
        {'habits': habits, 'completed_habit_ids': completed_habit_ids},
    )

@login_required
def Habit_Create(request):
    if request.method=='POST':
        form=HabitForm(request.POST)
        if form.is_valid():
            habit=form.save(commit=False)
            habit.user=request.user
            habit.save()
            return redirect('habit_list')
    else:
        form=HabitForm()
    return render(request,'habit_form.html',{'form':form})

@login_required
def Habit_Update(request,pk):
    habit=get_object_or_404(Habit,pk=pk,user=request.user)
    if request.method=='POST':
        form=HabitForm(request.POST,instance=habit)
        if form.is_valid():
            form.save()
            return redirect('habit_list')
    else:
        form=HabitForm(instance=habit)
    return render(request,'habit_form.html',{'form':form})

@login_required
def Habit_Delete(request,pk):
    habit=get_object_or_404(Habit,pk=pk,user=request.user)
    if request.method=='POST':
        habit.delete()
        return redirect('habit_list')
    return render(request,'delete_confirm.html',{'object':habit,'cancel_url':'habit_list'})

@login_required
def Habit_complete_view(request, pk):
    habit=get_object_or_404(Habit, pk=pk, user=request.user)
    if request.method=='POST':
        today=timezone.localdate()
        log=HabitLog.objects.filter(habit=habit, date=today).first()
        if log is None:
            log=HabitLog(habit=habit, is_completed=True)
        else:
            log.is_completed=not log.is_completed
        log.save()
    return redirect('habit_list')


# # # # # # PersonalInventory


@login_required
def PersonalInventory_list_view(request):
    products=PersonalInventory.objects.filter(user=request.user)
    return render(request,'inventory_list.html',{'products':products})

@login_required
def Inventory_Create(request):
    if request.method=='POST':
        form=PersonalInventoryForm(request.POST)
        if form.is_valid():
            product=form.save(commit=False)
            product.user=request.user
            product.save()
            return redirect('inventory_list')
    else:
        form=PersonalInventoryForm()
    return render(request,'inventory_form.html',{'form':form})

@login_required
def Inventory_Update(request, pk):
    product=get_object_or_404(PersonalInventory,pk=pk,user=request.user)
    if request.method=='POST':
        form=PersonalInventoryForm(request.POST,instance=product)
        if form.is_valid():
            form.save()
            return redirect('inventory_list')
    else:
        form=PersonalInventoryForm(instance=product)
    return render(request,'inventory_form.html',{'form':form})

@login_required
def Inventory_Delete(request, pk):
    product=get_object_or_404(PersonalInventory,pk=pk,user=request.user)
    if request.method=='POST':
        product.delete()
        return redirect('inventory_list')
    return render(request,'delete_confirm.html',{'object':product,'cancel_url':'inventory_list'})