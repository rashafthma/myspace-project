from django.shortcuts import render,redirect,get_object_or_404
from django.contrib.auth import login,authenticate, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.utils import timezone
from .models import LinkVault,StuffFinder,Habit,HabitLog,PersonalInventory
from .forms import UserRegisterForm,LinkVaultForm,StuffFinderForm,HabitForm,HabitLogForm,PersonalInventoryForm

# Create your views here.
def Home(request):
    return render(request, 'home.html')

def Register(request):
    form = UserRegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect('dashboard')
    return render(request, 'register.html', {'form': form})

def Login(request):
    if request.method=='POST':
        username=request.POST.get('username')
        password=request.POST.get('password')

        user=authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect('dashboard')
    return render(request,'login.html')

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
        if form.is_valid():
            if (
                request.FILES.get('image')
                and settings.IS_VERCEL
                and not settings.CLOUDINARY_CONFIGURED
            ):
                form.add_error(
                    'image',
                    'Image uploads are unavailable because Cloudinary is not configured.',
                )
            else:
                item=form.save(commit=False)
                item.user=request.user
                item.save()
                return redirect('stufffinder_list')
    else:
        form=StuffFinderForm()
    return render(request,'stufffinder_form.html',{'form':form})

@login_required
def StuffFinder_Update(request,pk):
    item=get_object_or_404(StuffFinder,pk=pk,user=request.user)
    if request.method=='POST':
        form=StuffFinderForm(request.POST,request.FILES,instance=item)
        if form.is_valid():
            if (
                request.FILES.get('image')
                and settings.IS_VERCEL
                and not settings.CLOUDINARY_CONFIGURED
            ):
                form.add_error(
                    'image',
                    'Image uploads are unavailable because Cloudinary is not configured.',
                )
            else:
                form.save()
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
    return render(request,'habit_list.html',{'habits':habits})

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
        log, created=HabitLog.objects.get_or_create(habit=habit,date=today)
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
            product.save()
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