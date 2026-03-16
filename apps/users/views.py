"""
users/views.py — Vues pour la gestion des profils et l'authentification.
"""
from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.forms import UserCreationForm
from .models import CustomUser

class UserRegistrationForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ("email", "first_name", "last_name", "role")

def user_login(request):
    """Connexion avec redirection intelligente par rôle."""
    if request.user.is_authenticated:
        return redirect_role_based(request.user)
        
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        user = authenticate(request, username=email, password=password)
        
        if user is not None:
            login(request, user)
            return redirect_role_based(user)
        else:
            messages.error(request, "Email ou mot de passe incorrect.")
            
    return render(request, 'users/login.html')

def user_register(request):
    """Enregistrement d'un nouvel utilisateur."""
    if request.user.is_authenticated:
        return redirect_role_based(request.user)

    if request.method == 'POST':
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        password = request.POST.get('password')
        role = request.POST.get('role')
        promotion = request.POST.get('promotion')
        grade = request.POST.get('grade')
        domaine = request.POST.get('domaine')
        domaine_recherche = request.POST.get('domaine_recherche')

        if CustomUser.objects.filter(email=email).exists():
            messages.error(request, "Cet email est déjà utilisé.")
        else:
            # Générer un username unique à partir de l'email
            base_username = email.split('@')[0]
            username = base_username
            counter = 1
            while CustomUser.objects.filter(username=username).exists():
                username = f"{base_username}{counter}"
                counter += 1

            user = CustomUser.objects.create_user(
                email=email,
                username=username,
                password=password,
                first_name=first_name,
                last_name=last_name,
                role=role
            )

            # Création des profils selon le rôle
            if role == 'student':
                from apps.academic.models import Promotion
                promo_obj = None
                if promotion:
                    promo_obj = Promotion.objects.filter(name=promotion).first()
                from .models import StudentProfile
                StudentProfile.objects.create(user=user, student_id=username, promotion=promo_obj, enrollment_year=2026)
            elif role == 'teacher':
                from .models import TeacherProfile
                TeacherProfile.objects.create(
                    user=user,
                    teacher_id=username,
                    grade=grade or '',
                    specialization=domaine or '',
                    department=None,
                )
            elif role == 'researcher':
                from .models import ResearcherProfile
                ResearcherProfile.objects.create(user=user, research_field=domaine_recherche or '')

            login(request, user)
            messages.success(request, f"Bienvenue, {first_name} ! Votre compte a été créé.")
            return redirect_role_based(user)

    return render(request, 'users/register.html')

def redirect_role_based(user):
    """Redirige l'utilisateur vers son espace dédié selon son rôle."""
    if user.is_superuser:
        return redirect('core_admin:dashboard')
    elif user.role == 'admin':
        return redirect('core_admin:dashboard')
    elif user.role == 'teacher':
        return redirect('core:dashboard_teacher')
    elif user.role == 'student':
        return redirect('core:dashboard_student')
    elif user.role == 'researcher':
        return redirect('core:dashboard')
    return redirect('core:landing')

@login_required
def profile(request):
    """Affiche le profil de l'utilisateur connecté."""
    return render(request, 'users/profile.html', {'user': request.user})

@login_required
def profile_edit(request):
    """Modification du profil utilisateur."""
    from apps.academic.models import Promotion
    user = request.user
    org = getattr(user, 'organization', None)
    promotions = Promotion.objects.all()
    if org:
        promotions = promotions.filter(department__organization=org)

    if request.method == 'POST':
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.bio = request.POST.get('bio', user.bio)
        user.phone = request.POST.get('phone', user.phone)
        user.website = request.POST.get('website', user.website)
        user.linkedin = request.POST.get('linkedin', user.linkedin)
        user.github = request.POST.get('github', user.github)
        
        # Gestion spécifique aux rôles
        if user.role == 'teacher':
            from .models import TeacherProfile
            profile, created = TeacherProfile.objects.get_or_create(
                user=user,
                defaults={'teacher_id': f"T-{user.id}"} # Fallback ID if not set
            )
            profile.specialization = request.POST.get('specialization', profile.specialization)
            profile.save()
        elif user.role == 'student':
            from .models import StudentProfile
            import datetime
            now = datetime.datetime.now()
            
            profile, created = StudentProfile.objects.get_or_create(
                user=user,
                defaults={
                    'student_id': f"S-{user.id}-{now.year}",
                    'enrollment_year': now.year
                }
            )
            
            # Update promo
            promo_id = request.POST.get('promotion')
            if promo_id:
                try:
                    profile.promotion = Promotion.objects.get(id=promo_id)
                except (Promotion.DoesNotExist, ValueError):
                    pass
            
            # Update enrollment year
            e_year = request.POST.get('enrollment_year')
            if e_year:
                try:
                    profile.enrollment_year = int(e_year)
                except ValueError:
                    pass
            
            # Safety check: if enrollment_year is still null (e.g. from existing bad data)
            if not profile.enrollment_year:
                profile.enrollment_year = now.year
            if not profile.student_id:
                profile.student_id = f"S-{user.id}-{now.year}"
                    
            profile.save()

        if 'avatar' in request.FILES:
            user.avatar = request.FILES['avatar']
        user.save()
        messages.success(request, "Profil mis à jour avec succès.")
        return redirect('users:profile')
        
    return render(request, 'users/profile_edit.html', {
        'user': user,
        'promotions': promotions
    })
