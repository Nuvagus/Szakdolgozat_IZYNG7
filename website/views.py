from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.http import JsonResponse
import json
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django import forms
from .utils import role_required
from .forms import SignUpForm, AddRecordForm
from . import models

# Create your views here.
def home(request):
    """Landing page with friendly description and gallery"""
    # Get latest events with images for the gallery
    gallery_events = models.Event.objects.exclude(image='').order_by('-created_at')[:6]
    return render(request, 'landing.html', {'gallery_events': gallery_events})

def events_list(request):
    """List of all events with filtering"""
    events = models.Event.objects.all()
    
    # Get unique event types for filter
    event_types = events.values_list('type', flat=True).distinct()
    
    # Filter by type if provided
    selected_type = request.GET.get('type')
    if selected_type:
        events = events.filter(type=selected_type)
    
    # Filter by date range
    date_filter = request.GET.get('date_filter')
    today = timezone.now().date()
    
    if date_filter == 'past':
        events = events.filter(date__lt=today)
    else:
        # Default to upcoming events
        date_filter = 'upcoming'
        events = events.filter(date__gte=today)
    
    # Final ordering
    events = events.order_by('date')
    
    return render(request, 'events_list.html', {
        'events': events,
        'event_types': event_types,
        'selected_type': selected_type,
        'date_filter': date_filter
    })

def parent_list(request):
    parents = models.Parent.objects.all().order_by('name1')
    return render(request, 'parent_list.html', {'parents': parents})

@login_required
def children_list(request):
    if hasattr(request.user, 'profile'):
        role = request.user.profile.role
        
        if role == 'parent':
            # Parents can only see their own children
            children = models.Child.objects.select_related('parent').filter(
                parent__user=request.user
            ).order_by('name1')
        elif role in ['leader', 'camp_leader']:
            # Leaders and camp leaders can see all children
            children = models.Child.objects.select_related('parent').all().order_by('name1')
        else:
            # If role is not recognized, show nothing
            children = models.Child.objects.none()
    else:
        # If no profile, show nothing
        children = models.Child.objects.none()
        
    return render(request, 'children_list.html', {
        'children': children,
        'show_add_button': request.user.profile.role == 'parent' if hasattr(request.user, 'profile') else False
    })

@login_required
def applications(request):
    event_id = request.GET.get('event')
    registrations = models.EventParticipants.objects.select_related('event', 'child', 'parent')

    if hasattr(request.user, 'profile'):
        role = request.user.profile.role
        
        if role == 'parent':
            # Parents can only see their own children's applications
            registrations = registrations.filter(parent__user=request.user)
        elif role == 'leader':
            # Leaders can see applications for their events
            registrations = registrations.filter(event__eventparticipants__leader__user=request.user)
        elif role == 'camp_leader':
            # Camp leaders can see all applications
            pass
        else:
            # If role is not recognized, show nothing
            registrations = registrations.none()
    else:
        # If no profile, show nothing
        registrations = registrations.none()

    # Filter by event if event_id is provided
    if event_id:
        registrations = registrations.filter(event_id=event_id)

    # Get all events for the filter dropdown
    events = models.Event.objects.all().order_by('-date')
    
    return render(request, 'applications.html', {
        'registrations': registrations,
        'events': events,
        'selected_event': event_id
    })

def login_user(request):
    #Check to see if logging in
    if request.method == "POST":
        username = request.POST['username']
        password = request.POST['password']
        # Authenticate
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, ("Sikeres bejelentkezés!"))
            return redirect('home')
        else:
            messages.success(request, ("Hibás felhasználónév vagy jelszó. Próbáld újra!"))
            return redirect('login')
    else:
        return render(request, 'login.html', {})

def logout_user(request):
    logout(request)
    messages.success(request, ("Sikeres kijelentkezés!"))
    return redirect('home')

def register_user(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            form.save()
            # Authenticate and login
            username = form.cleaned_data['username']
            password = form.cleaned_data['password1']
            user = authenticate(username=username, password=password)
            login(request, user)
            messages.success(request, ("Sikeres regisztráció és bejelentkezés!"))
            return redirect('home')
    else:
        form = SignUpForm()
        return render(request, 'register.html', {'form':form})
    return render(request, 'register.html', {'form':form})

def event_detail(request, event_id):
    event = get_object_or_404(models.Event, id=event_id)
    children = []
    is_past_event = event.date.date() < timezone.now().date()

    if request.user.is_authenticated:
        parent = models.Parent.objects.filter(user=request.user).first()
        if parent:
            children = models.Child.objects.filter(parent=parent)
    return render(request, 'event_detail.html', {'event': event, 'children': children, 'is_past_event': is_past_event})

@login_required
def register_for_event(request, event_id):
    event = get_object_or_404(models.Event, id=event_id)
    if event.date.date() < timezone.now().date():
        messages.error(request, "Erre az eseményre már nem lehet jelentkezni.")
        return redirect('event_detail', event_id=event.id)

    parent = models.Parent.objects.filter(user=request.user).first()
    children = models.Child.objects.filter(parent=parent)

    if request.method == 'POST':
        child_id = request.POST.get('child_id')
        if not child_id:
            messages.warning(request, "Válassz egy gyereket a regisztrációhoz!")
        else:
            child = get_object_or_404(models.Child, id=child_id)
            if models.Registration.objects.filter(event=event, registered_child=child).exists():
                messages.warning(request, "Ez a gyerek már regisztrálva van erre az eseményre.")
            else:
                models.Registration.objects.create(event=event, parent=parent, registered_child=child)
                messages.success(request, f"{child.name1} {child.name2} sikeresen regisztrálva lett!")
                return redirect('registrations')

    return render(request, 'register_for_event.html', {'event': event, 'children': children})

@login_required
def registrations(request):
    if hasattr(request.user, "profile"):
        role = request.user.profile.role
        if role == "camp_leader":
            regs = models.Registration.objects.select_related('event', 'parent', 'registered_child')

        elif role == "leader":
            regs = models.Registration.objects.filter(event__eventparticipants__leader__user=request.user).distinct()

        elif role == "parent":
            regs = models.Registration.objects.filter(parent__user=request.user).select_related('event', 'registered_child')

        else:
            regs = models.Registration.objects.none()
    else:
        regs = models.Registration.objects.none()

    return render(request, 'registrations.html', {'registrations': regs})
@login_required
def registration_detail(request, registration_id):
    registration = get_object_or_404(
        models.Registration.objects.select_related('event', 'parent', 'registered_child'),
        id=registration_id
    )
    return render(request, 'registration_detail.html', {'registration': registration})

@role_required("camp_leader")
def admin_dashboard(request):
    parents = models.Parent.objects.count()
    children = models.Child.objects.count()
    events = models.Event.objects.count()
    registrations = models.Registration.objects.count()
    return render(request, "camp_dashboard.html", {
        "parents": parents,
        "children": children,
        "events": events,
        "registrations": registrations
    })

class AddChildForm(forms.ModelForm):
    class Meta:
        model = models.Child
        fields = ["name1", "name2", "born_at", "born_where", "address", "taj_number", "gender", "team"]
        widgets = {
            "born_at": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "born_where": forms.TextInput(attrs={"class": "form-control"}),
            "address": forms.TextInput(attrs={"class": "form-control"}),
            "taj_number": forms.TextInput(attrs={"class": "form-control"}),
            "name1": forms.TextInput(attrs={"class": "form-control"}),
            "name2": forms.TextInput(attrs={"class": "form-control"}),
            "gender": forms.Select(attrs={"class": "form-select"}),
            "team": forms.TextInput(attrs={"class": "form-control"}),
        }

@login_required
def add_child(request):
    """Bejelentkezett szülő új gyermeket vehet fel"""
    parent = models.Parent.objects.filter(user=request.user).first()
    if not parent:
        messages.warning(request, "Előbb hozz létre szülői profilt.")
        return redirect('home')

    form = AddChildForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        child = form.save(commit=False)
        child.parent = parent
        child.save()
        messages.success(request, "Gyermek sikeresen hozzáadva!")
        return redirect('children_list')

    return render(request, "add_child.html", {"form": form})

class GuestRegistrationForm(forms.Form):
    parent_name1 = forms.CharField(label="Szülő vezetékneve", widget=forms.TextInput(attrs={"class": "form-control"}))
    parent_name2 = forms.CharField(label="Szülő keresztneve", widget=forms.TextInput(attrs={"class": "form-control"}))
    email = forms.EmailField(label="Email", widget=forms.EmailInput(attrs={"class": "form-control"}))
    phone_number = forms.CharField(label="Telefonszám", widget=forms.TextInput(attrs={"class": "form-control"}))
    child_name1 = forms.CharField(label="Gyermek vezetékneve", widget=forms.TextInput(attrs={"class": "form-control"}))
    child_name2 = forms.CharField(label="Gyermek keresztneve", widget=forms.TextInput(attrs={"class": "form-control"}))
    born_at = forms.DateField(label="Születési idő", widget=forms.DateInput(attrs={"type": "date", "class": "form-control"}))
    born_where = forms.CharField(label="Születési hely", widget=forms.TextInput(attrs={"class": "form-control"}))
    address = forms.CharField(label="Lakcím", widget=forms.TextInput(attrs={"class": "form-control"}))
    taj_number = forms.CharField(label="TAJ-szám", widget=forms.TextInput(attrs={"class": "form-control"}))
    team = forms.CharField(required=False, label="Csapat (opcionális)", widget=forms.TextInput(attrs={"class": "form-control"}))


def guest_registration(request, event_id):
    event = get_object_or_404(models.Event, id=event_id)
    if event.date.date() < timezone.now().date():
        messages.error(request, "Erre az eseményre már nem lehet jelentkezni.")
        return redirect('event_detail', event_id=event.id)

    form = GuestRegistrationForm(request.POST or None)

    if request.method == "POST" and form.is_valid():

        parent = models.Parent.objects.create(
            username=form.cleaned_data["email"],
            name1=form.cleaned_data["parent_name1"],
            name2=form.cleaned_data["parent_name2"],
            email=form.cleaned_data["email"],
            phone_number=form.cleaned_data["phone_number"]
        )

        child = models.Child.objects.create(
            parent=parent,
            name1=form.cleaned_data["child_name1"],
            name2=form.cleaned_data["child_name2"],
            born_at=form.cleaned_data["born_at"],
            born_where=form.cleaned_data["born_where"],
            address=form.cleaned_data["address"],
            taj_number=form.cleaned_data["taj_number"],
            team=form.cleaned_data["team"]
        )
        models.Registration.objects.create(event=event, parent=parent, registered_child=child)
        messages.success(request, "Sikeres jelentkezés! Hamarosan felvesszük önnel a kapcsolatot.")
        return redirect("home")

    return render(request, "guest_registration.html", {"form": form, "event": event})

@role_required("camp_leader")
def camp_dashboard(request):
    # Basic Counters
    stats = {
        "parents": models.Parent.objects.count(),
        "children": models.Child.objects.count(),
        "leaders": models.Leader.objects.count(),
        "events": models.Event.objects.count(),
        "registrations": models.Registration.objects.count(),
        "pending": models.Registration.objects.filter(status="pending").count(),
        "approved": models.Registration.objects.filter(status="approved").count(),
        "rejected": models.Registration.objects.filter(status="rejected").count(),
        "registrations_by_event": [],
        "children_by_age": {"0-5": 0, "6-10": 0, "11-14": 0, "15+": 0},
    }

    # Data for charts - Status Distribution
    stats["status_data"] = [stats["approved"], stats["pending"], stats["rejected"]]

    # Data for charts - Registrations per upcoming event
    upcoming_events = models.Event.objects.filter(date__gte=timezone.now()).order_by('date')[:5]
    event_labels = []
    event_data = []
    for event in upcoming_events:
        count = models.Registration.objects.filter(event=event).count()
        event_labels.append(event.name)
        event_data.append(count)
    
    stats["event_labels"] = event_labels
    stats["event_data"] = event_data

    # Data for charts - Children Age Distribution
    # This is an approximation as we don't have a direct 'age' field, so we calculate from born_at
    children = models.Child.objects.all()
    today = timezone.now().date()
    for child in children:
        if child.born_at:
            age = (today - child.born_at).days // 365
            if age <= 5:
                stats["children_by_age"]["0-5"] += 1
            elif age <= 10:
                stats["children_by_age"]["6-10"] += 1
            elif age <= 14:
                stats["children_by_age"]["11-14"] += 1
            else:
                stats["children_by_age"]["15+"] += 1
    
    stats["age_data"] = list(stats["children_by_age"].values())

    # Recent activity - Registrations (using ID as proxy for time)
    recent_registrations = models.Registration.objects.select_related('event', 'registered_child', 'parent').order_by('-id')[:5]

    return render(request, "camp_dashboard.html", {
        "stats": stats,
        "recent_registrations": recent_registrations
    })

@role_required("camp_leader")
def update_registration_status(request, registration_id, status):
    registration = get_object_or_404(models.Registration, id=registration_id)
    if status not in ["approved", "rejected", "pending"]:
        messages.error(request, "Érvénytelen státusz!")
        return redirect("registrations")

    registration.status = status
    registration.save()
    messages.success(request, f"Jelentkezés státusza frissítve: {status}.")
    return redirect("registrations")

class AddEventForm(forms.ModelForm):
    class Meta:
        model = models.Event
        fields = ["name", "type", "description", "date", "location", "image"]
        labels = {
            "name": "Esemény neve",
            "type": "Típus",
            "description": "Leírás",
            "date": "Időpont",
            "location": "Helyszín",
            "image": "Kép",
        }
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "type": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "date": forms.DateTimeInput(attrs={"type": "datetime-local", "class": "form-control"}),
            "location": forms.TextInput(attrs={"class": "form-control"}),
            "image": forms.FileInput(attrs={"class": "form-control"}),
        }

@role_required("camp_leader")
def add_event(request):
    """Táborvezető új eseményt hozhat létre (képpel együtt)"""
    form = AddEventForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Esemény sikeresen létrehozva!")
        return redirect('home')
    return render(request, "add_event.html", {"form": form})