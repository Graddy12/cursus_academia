"""
config/urls.py — URLs racines du projet SaaS CURSUS ACADEMIA.
Chaque app dispose de ses propres URLs avec namespace.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

admin.site.site_header = "CURSUS ACADEMIA Administration"
admin.site.site_title = "CURSUS ACADEMIA Admin"
admin.site.index_title = "Tableau de bord administrateur"

# Inject dashboard stats into admin context
_original_each_context = admin.AdminSite.each_context

def _each_context_with_stats(self, request):
    context = _original_each_context(self, request)
    # Lazy imports to avoid circular imports
    from django.utils import timezone
    from django.db.models import Count, Sum, Avg, Q
    from apps.users.models import CustomUser
    from apps.classes.models import Classroom
    from apps.exams.models import Exam, ExamAttempt
    from apps.assignments.models import Assignment, Submission, Grade
    from apps.projects.models import Project
    from apps.tenants.models import Organization, Subscription, Plan
    from apps.academic.models import Department, Promotion, Subject, Enrollment
    from apps.core.models import Message, SystemAnnouncement, SystemSettings
    from core_admin.models import AuditLog

    now = timezone.now()
    thirty_days_ago = now - timezone.timedelta(days=30)
    seven_days_ago = now - timezone.timedelta(days=7)
    today = now.date()

    # Users stats
    all_users = CustomUser.objects.all()
    total_users = all_users.count()
    students_count = all_users.filter(role='student').count()
    teachers_count = all_users.filter(role='teacher').count()
    admins_count = all_users.filter(role='admin').count()
    active_users = all_users.filter(is_active=True).count()
    inactive_users = all_users.filter(is_active=False).count()
    new_users_30d = all_users.filter(date_joined__gte=thirty_days_ago).count()
    new_users_7d = all_users.filter(date_joined__gte=seven_days_ago).count()
    recent_users = all_users.order_by('-date_joined')[:8]

    # Classes stats
    all_classes = Classroom.objects.all()
    total_classes = all_classes.count()
    active_classes = all_classes.filter(is_active=True).count()
    recent_classes = all_classes.order_by('-created_at')[:5]

    # Exams stats
    all_exams = Exam.objects.all()
    total_exams = all_exams.count()
    published_exams = all_exams.filter(is_published=True).count()
    all_attempts = ExamAttempt.objects.all()
    total_attempts = all_attempts.count()
    submitted_attempts = all_attempts.filter(is_submitted=True).count()
    avg_score = all_attempts.filter(is_submitted=True, score__isnull=False).aggregate(avg=Avg('score'))['avg']
    recent_exams = all_exams.order_by('-created_at')[:5]

    # Assignments stats
    all_assignments = Assignment.objects.all()
    total_assignments = all_assignments.count()
    all_submissions = Submission.objects.all()
    total_submissions = all_submissions.filter(is_latest=True).count()
    graded_count = Grade.objects.count()
    pending_grading = total_submissions - graded_count if total_submissions > graded_count else 0

    # Projects stats
    total_projects = Project.objects.count()
    public_projects = Project.objects.filter(visibility='public').count()

    # Organizations & SaaS
    total_orgs = Organization.objects.count()
    active_orgs = Organization.objects.filter(is_active=True).count()
    verified_orgs = Organization.objects.filter(is_verified=True).count()
    total_subscriptions = Subscription.objects.count()
    active_subs = Subscription.objects.filter(status='active').count()
    trial_subs = Subscription.objects.filter(status='trial').count()
    total_plans = Plan.objects.count()

    # Academic
    total_departments = Department.objects.count()
    total_promotions = Promotion.objects.count()
    total_subjects = Subject.objects.count()
    total_enrollments = Enrollment.objects.count()

    # System
    total_messages = Message.objects.count()
    unread_messages = Message.objects.filter(is_read=False).count()
    active_announcements = SystemAnnouncement.objects.filter(is_active=True).count()
    total_audit_logs = AuditLog.objects.count()
    recent_logs = AuditLog.objects.order_by('-timestamp')[:5]

    # Maintenance mode
    try:
        sys_settings = SystemSettings.objects.first()
        maintenance_mode = sys_settings.maintenance_mode if sys_settings else False
    except Exception:
        maintenance_mode = False

    context['stats'] = {
        # Users
        'total_users': total_users,
        'students': students_count,
        'teachers': teachers_count,
        'admins': admins_count,
        'active_users': active_users,
        'inactive_users': inactive_users,
        'new_users_30d': new_users_30d,
        'new_users_7d': new_users_7d,
        'recent_users': recent_users,
        # Classes
        'total_classes': total_classes,
        'classes': active_classes,
        'recent_classes': recent_classes,
        # Exams
        'exams': total_exams,
        'exams_published': published_exams,
        'attempts': submitted_attempts,
        'total_attempts': total_attempts,
        'avg_exam_score': round(avg_score, 1) if avg_score else 0,
        'recent_exams': recent_exams,
        # Assignments
        'assignments': total_assignments,
        'submissions': total_submissions,
        'graded': graded_count,
        'pending_grading': pending_grading,
        # Projects
        'projects': total_projects,
        'public_projects': public_projects,
        # Organizations
        'total_orgs': total_orgs,
        'active_orgs': active_orgs,
        'verified_orgs': verified_orgs,
        'total_subscriptions': total_subscriptions,
        'active_subs': active_subs,
        'trial_subs': trial_subs,
        'total_plans': total_plans,
        # Academic
        'departments': total_departments,
        'promotions': total_promotions,
        'subjects': total_subjects,
        'enrollments': total_enrollments,
        # System
        'total_messages': total_messages,
        'unread_messages': unread_messages,
        'active_announcements': active_announcements,
        'audit_logs': total_audit_logs,
        'recent_logs': recent_logs,
        'maintenance_mode': maintenance_mode,
    }
    return context

admin.AdminSite.each_context = _each_context_with_stats

urlpatterns = [
    path('admin/', admin.site.urls),

    # ─── SaaS & Multi-Tenant ──────────────────────────────────────────────────
    path('org/', include('apps.tenants.urls', namespace='tenants')),
    path('platform/', include('apps.platform.urls', namespace='platform')),

    # ─── App principale ───────────────────────────────────────────────────────
    path('', include('apps.core.urls', namespace='core')),
    path('auth/', include('apps.users.urls', namespace='users')),
    path('academic/', include('apps.academic.urls', namespace='academic')),
    path('assignments/', include('apps.assignments.urls', namespace='assignments')),
    path('exams/', include('apps.exams.urls', namespace='exams')),
    path('projects/', include('apps.projects.urls', namespace='projects')),
    path('classes/', include('apps.classes.urls', namespace='classes')),
    path('core-admin/', include('core_admin.urls')),
]

# Servir les fichiers media en développement
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
