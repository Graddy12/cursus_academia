"""
core_admin/views.py — Vues d'administration sécurisées et avancées.
"""
import time
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate
from django.contrib.auth.decorators import user_passes_test
from django.utils import timezone
from django.contrib import messages
from django.db.models import Count
from django.contrib.contenttypes.models import ContentType
from django.core.paginator import Paginator

from .models import AuditLog
from .decorators import admin_password_required
from apps.users.models import CustomUser, StudentProfile, TeacherProfile
from apps.academic.models import Promotion, Department, GradingSheet
from apps.classes.models import Classroom
from apps.exams.models import Exam
from apps.assignments.models import Assignment

import openpyxl
from openpyxl.styles import Font, Alignment as XLAlignment, PatternFill
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from django.http import HttpResponse

def superuser_required(function):
    return user_passes_test(lambda u: u.is_authenticated and u.is_superuser)(function)

@superuser_required
def admin_dashboard(request):
    """Tableau de bord statistique général pour les administrateurs."""
    logs = AuditLog.objects.all()[:5]
    now = timezone.now()
    
    stats = {
        'total_users': CustomUser.objects.count(),
        'total_teachers': CustomUser.objects.filter(role='teacher').count(),
        'total_students': CustomUser.objects.filter(role='student').count(),
        'total_classes': Classroom.objects.count(),
        'total_exams': Exam.objects.count(),
        'active_exams': Exam.objects.filter(available_until__gt=now, available_from__lt=now).count(),
        'total_tp': Assignment.objects.count(),
    }
    
    from apps.core.models import SystemSettings, SystemAnnouncement
    system_settings = SystemSettings.load()
    recent_announcements = SystemAnnouncement.objects.all()[:5]
    
    return render(request, 'core_admin/dashboard.html', {
        'stats': stats,
        'recent_logs': logs,
        'system_settings': system_settings,
        'system_announcements': recent_announcements,
    })

def verify_password(request):
    """Vue de vérification du mot de passe admin."""
    if request.method == 'POST':
        password = request.POST.get('password')
        user = authenticate(username=request.user.email, password=password)
        
        if user and user.is_superuser:
            request.session['admin_last_verified'] = time.time()
            post_url = request.session.pop('admin_post_verify_url', 'core_admin:dashboard')
            return redirect(post_url)
        else:
            messages.error(request, "Mot de passe incorrect ou permissions insuffisantes.")
            
    return render(request, 'core_admin/verify_password.html')

# --- Gestion des Utilisateurs ---

@superuser_required
def admin_users(request):
    """Liste des utilisateurs avec filtres par rôle."""
    role_filter = request.GET.get('role', 'admin')
    
    users_list = CustomUser.objects.all().order_by('-date_joined')
    if role_filter in ['admin', 'teacher', 'student']:
        users_list = users_list.filter(role=role_filter)
        
    paginator = Paginator(users_list, 20)
    page_obj = paginator.get_page(request.GET.get('page'))
    
    return render(request, 'core_admin/user_list.html', {
        'page_obj': page_obj,
        'current_role': role_filter
    })

@admin_password_required
def suspend_user(request, user_id):
    """Suspendre un utilisateur pour raisons de sécurité ou disciplinaires."""
    user_to_suspend = get_object_or_404(CustomUser, pk=user_id)
    if user_to_suspend.is_superuser and not request.user.is_superuser: # Protection extra
        messages.error(request, "Seul un super-administrateur peut modifier un autre administrateur.")
        return redirect('core_admin:admin_users')
        
    user_to_suspend.is_active = not user_to_suspend.is_active
    user_to_suspend.save()
    
    action = 'USER_SUSPEND' if not user_to_suspend.is_active else 'USER_ACTIVATE'
    desc = f"{'Suspension' if not user_to_suspend.is_active else 'Activation'} de {user_to_suspend.email}"
    
    AuditLog.objects.create(
        actor=request.user,
        action_type=action,
        description=desc,
        ip_address=request.META.get('REMOTE_ADDR'),
        content_type=ContentType.objects.get_for_model(CustomUser),
        object_id=user_to_suspend.id
    )
    
    messages.success(request, desc)
    # Redirect back to the same role filter
    return redirect(f"{request.META.get('HTTP_REFERER', '/admin-adv/users/')}?role={user_to_suspend.role}")

@superuser_required
def user_activity(request, user_id):
    """Surveillance d'activité : Affiche les logs spécifiques d'un utilisateur."""
    user = get_object_or_404(CustomUser, pk=user_id)
    user_logs = AuditLog.objects.filter(actor=user).order_by('-timestamp')
    
    # On peut aussi inclure les logs concernant cet utilisateur (ex: sa suspension)
    concerning_logs = AuditLog.objects.filter(
        content_type=ContentType.objects.get_for_model(CustomUser),
        object_id=user.id
    ).order_by('-timestamp')
    
    return render(request, 'core_admin/user_activity.html', {
        'viewed_user': user,
        'user_logs': user_logs,
        'concerning_logs': concerning_logs
    })

# --- Gestion des Classes ---

@superuser_required
def admin_classes(request):
    """Liste exhaustive des classes avec statistiques et filtres."""
    classes = Classroom.objects.annotate(
        student_count=Count('students', distinct=True),
        exam_count=Count('exams', distinct=True),
        module_count=Count('modules', distinct=True)
    ).select_related('teacher', 'semester__promotion')
    
    return render(request, 'core_admin/class_list.html', {'classes': classes})

@superuser_required
def admin_class_detail(request, class_id):
    """Vue experte d'une classe pour l'administration."""
    classroom = get_object_or_404(Classroom.objects.select_related('teacher', 'semester__promotion'), pk=class_id)
    
    # Ressources, Examens et TPs
    modules = classroom.modules.all()
    exams = classroom.exams.all()
    assignments = Assignment.objects.filter(classroom=classroom)
    
    # Étudiants inscrits
    enrolled_students = classroom.students.all()
    
    # Présences
    attendances = classroom.attendances.all().order_by('-date')
    
    # Note: On ne transmet PAS les notes ici selon la demande
    
    return render(request, 'core_admin/class_detail.html', {
        'classroom': classroom,
        'modules': modules,
        'exams': exams,
        'assignments': assignments,
        'students': enrolled_students,
        'attendances': attendances
    })

# --- Gestion des Examens ---

@superuser_required
def admin_exams(request):
    """Liste exhaustive des examens avec statistiques et filtrage par statut."""
    status_filter = request.GET.get('status', 'all')
    now = timezone.now()
    
    exams = Exam.objects.all().select_related('classroom', 'created_by').order_by('-created_at')
    
    # Statistiques globales
    total_exams = exams.count()
    active_now = exams.filter(available_until__gt=now, available_from__lt=now, is_published=True).count()
    
    if status_filter == 'active':
        exams = [e for e in exams if e.get_availability_status() == 'available']
    elif status_filter == 'ended':
        exams = [e for e in exams if e.get_availability_status() == 'ended']
    elif status_filter == 'scheduled':
        exams = [e for e in exams if e.get_availability_status() == 'not_started']
        
    return render(request, 'core_admin/exam_list.html', {
        'exams': exams,
        'total_exams': total_exams,
        'active_exams': active_now,
        'current_status': status_filter
    })

@superuser_required
def admin_exam_preview(request, exam_id):
    """Consultation d'un examen (Master Version) sans participation."""
    exam = get_object_or_404(Exam.objects.prefetch_related('questions__choices'), pk=exam_id)
    return render(request, 'core_admin/exam_preview.html', {'exam': exam})

@admin_password_required
def force_stop_exam(request, exam_id):
    """Force l'arrêt d'un examen en cours en avançant la date de fin."""
    exam = get_object_or_404(Exam, pk=exam_id)
    exam.available_until = timezone.now()
    exam.save()
    
    AuditLog.objects.create(
        actor=request.user,
        action_type='STOP_EXAM',
        description=f"Arrêt forcé de l'examen : {exam.title}",
        ip_address=request.META.get('REMOTE_ADDR'),
        content_type=ContentType.objects.get_for_model(Exam),
        object_id=exam.id
    )
    
    messages.warning(request, f"L'examen '{exam.title}' a été arrêté de force.")
    return redirect('core_admin:admin_exams')

# --- Logs et Audit ---

@superuser_required
def admin_logs(request):
    """Journal complet des actions sensibles."""
    logs_list = AuditLog.objects.all()
    paginator = Paginator(logs_list, 50)
    page_obj = paginator.get_page(request.GET.get('page'))
    
    return render(request, 'core_admin/log_list.html', {'page_obj': page_obj})

@admin_password_required
def delete_critical_object(request, model_type, object_id):
    """Suppression sécurisée (Classe, Examen) avec log d'audit."""
    if model_type == 'classroom':
        obj = get_object_or_404(Classroom, pk=object_id)
        action = 'DELETE_CLASS'
        redirect_url = 'core_admin:admin_classes'
    elif model_type == 'exam':
        obj = get_object_or_404(Exam, pk=object_id)
        action = 'DELETE_EXAM'
        redirect_url = 'core_admin:admin_exams'
    elif model_type == 'user':
        from apps.users.models import CustomUser
        obj = get_object_or_404(CustomUser, pk=object_id)
        if obj.is_superuser or obj == request.user:
            from django.contrib import messages
            messages.error(request, "Attention : Impossible de supprimer un super-administrateur ou vous-même via cette interface.")
            return redirect('core_admin:admin_users')
        action = 'DELETE_USER'
        redirect_url = 'core_admin:admin_users'
    else:
        return redirect('core_admin:dashboard')

    desc = f"Suppression critique de {model_type} : {obj}"
    AuditLog.objects.create(
        actor=request.user,
        action_type=action,
        description=desc,
        ip_address=request.META.get('REMOTE_ADDR')
    )
    
    obj.delete()
    messages.success(request, desc)
    return redirect(redirect_url)

# --- NOUVEAUX MODULES AVANCÉS ---

@superuser_required
def admin_academic(request):
    """Gestion de la structure académique."""
    departments = Department.objects.all()
    promotions = Promotion.objects.all().order_by('academic_year', 'level')
    grading_sheets = GradingSheet.objects.all()[:10]
    
    return render(request, 'core_admin/academic_manage.html', {
        'departments': departments,
        'promotions': promotions,
        'grading_sheets': grading_sheets
    })

@superuser_required
def admin_export_users(request, role_filter='all'):
    """Exportation experte des utilisateurs en Excel."""
    users = CustomUser.objects.all().order_by('role', 'last_name')
    if role_filter != 'all':
        users = users.filter(role=role_filter)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Utilisateurs UWB - {role_filter.upper()}"

    # Style
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="0047AB", end_color="0047AB", fill_type="solid")
    
    headers = ["ID", "Prénom", "Nom", "Email", "Rôle", "Date d'inscription", "Statut"]
    ws.append(headers)
    
    for cell in ws[1]:
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = XLAlignment(horizontal="center")

    for user in users:
        ws.append([
            str(user.id),
            user.first_name,
            user.last_name,
            user.email,
            user.get_role_display(),
            user.date_joined.strftime("%d/%m/%Y"),
            "Actif" if user.is_active else "Suspendu"
        ])

    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response['Content-Disposition'] = f'attachment; filename=UWB_Users_{timezone.now().strftime("%Y%m%d")}.xlsx'
    wb.save(response)
    return response

@superuser_required
def admin_export_classes_pdf(request):
    """Exportation du catalogue des classes en PDF."""
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="Catalogue_Classes_UWB.pdf"'

    doc = SimpleDocTemplate(response, pagesize=landscape(A4))
    elements = []
    styles = getSampleStyleSheet()
    
    elements.append(Paragraph("CURSUS ACADEMIA : Catalogue Officiel des Classes", styles['Title']))
    elements.append(Spacer(1, 12))
    
    data = [["Nom de la Classe", "Professeur", "Promotion", "Étudiants", "Code"]]
    classes = Classroom.objects.all().annotate(s_count=Count('students'))
    
    for c in classes:
        data.append([
            c.name,
            c.teacher.get_full_name(),
            str(c.semester.promotion.name if c.semester else "N/A"),
            str(c.s_count),
            c.invitation_code
        ])
    
    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0047AB")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey)
    ]))
    
    elements.append(table)
    doc.build(elements)
    return response

@superuser_required
def admin_broadcast(request):
    """Gestion et diffusion d'annonces globales."""
    from apps.core.models import SystemAnnouncement
    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        level = request.POST.get('level', 'info')
        target = request.POST.get('target', 'all')
        
        SystemAnnouncement.objects.create(
            title=title,
            content=content,
            level=level,
            target_role=target,
            author=request.user
        )
        messages.success(request, "L'annonce a été diffusée avec succès.")
        return redirect('core_admin:admin_broadcast')

    announcements = SystemAnnouncement.objects.all().order_by('-created_at')
    return render(request, 'core_admin/broadcast_manage.html', {
        'announcements': announcements
    })

@superuser_required
def delete_announcement(request, announcement_id):
    """Supprimer une annonce système."""
    from apps.core.models import SystemAnnouncement
    announcement = get_object_or_404(SystemAnnouncement, pk=announcement_id)
    announcement.delete()
    messages.success(request, "Annonce supprimée.")
    return redirect('core_admin:admin_broadcast')

@superuser_required
def toggle_maintenance(request):
    """Active ou désactive le mode maintenance."""
    from apps.core.models import SystemSettings
    settings = SystemSettings.load()
    settings.maintenance_mode = not settings.maintenance_mode
    settings.save()
    
    status = "activé" if settings.maintenance_mode else "désactivé"
    messages.warning(request, f"Le mode maintenance est désormais {status}.")
    return redirect('core_admin:dashboard')

@superuser_required
def admin_search(request):
    """Recherche globale d'utilisateurs et de classes."""
    query = request.GET.get('q', '')
    users = []
    classes = []
    
    if query:
        users = CustomUser.objects.filter(
            models.Q(email__icontains=query) | 
            models.Q(first_name__icontains=query) | 
            models.Q(last_name__icontains=query)
        )[:10]
        classes = Classroom.objects.filter(name__icontains=query)[:10]
        
    return render(request, 'core_admin/search_results.html', {
        'query': query,
        'users': users,
        'classes': classes
    })
