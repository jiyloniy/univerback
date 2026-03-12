from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Q, Count
from django.forms import inlineformset_factory
from .models import User, Faculty, Department, Group, Subject, SubjectSchedule, FaceImage, Attendance
from django.core.paginator import Paginator
from django.utils import timezone
from datetime import datetime, date
import json
import base64
import time
from django.core.files.base import ContentFile
from django.conf import settings


def admin_login(request):
    """Admin login view"""
    if request.user.is_authenticated:
        if request.user.is_admin():
            return redirect('admin_dashboard')
        elif request.user.is_dean():
            return redirect('dean_dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            if user.is_admin():
                login(request, user)
                messages.success(request, f"Xush kelibsiz, {user.get_full_name() or user.username}!")
                return redirect('admin_dashboard')
            elif user.is_dean():
                login(request, user)
                messages.success(request, f"Xush kelibsiz, {user.get_full_name() or user.username}!")
                return redirect('dean_dashboard')
            else:
                messages.error(request, "Sizda tizimga kirish huquqi yo'q!")
        else:
            messages.error(request, "Login yoki parol noto'g'ri!")
    
    return render(request, 'accounts/login.html')


@login_required
def admin_logout(request):
    """Admin logout view"""
    logout(request)
    messages.success(request, "Tizimdan muvaffaqiyatli chiqdingiz!")
    return redirect('admin_login')


@login_required
def admin_dashboard(request):
    """Admin dashboard view"""
    if not request.user.is_admin():
        messages.error(request, "Sizda admin panelga kirish huquqi yo'q!")
        return redirect('admin_login')
    
    # Statistics
    total_users = User.objects.count()
    admins = User.objects.filter(role='admin').count()
    deans = User.objects.filter(role='dean').count()
    teachers = User.objects.filter(role='teacher').count()
    staff = User.objects.filter(role='staff').count()
    students = User.objects.filter(role='student').count()
    
    # Other statistics
    total_faculties = Faculty.objects.count()
    total_departments = Department.objects.count()
    total_groups = Group.objects.count()
    
    # Attendance statistics (today)
    today = date.today()
    total_attendance = Attendance.objects.filter(date=today).count()
    present_today = Attendance.objects.filter(date=today, status='present').count()
    late_today = Attendance.objects.filter(date=today, status='late').count()
    absent_today = Attendance.objects.filter(date=today, status='absent').count()
    
    context = {
        'total_users': total_users,
        'admins': admins,
        'deans': deans,
        'teachers': teachers,
        'staff': staff,
        'students': students,
        'total_faculties': total_faculties,
        'total_departments': total_departments,
        'total_groups': total_groups,
        'total_attendance': total_attendance,
        'present_today': present_today,
        'late_today': late_today,
        'absent_today': absent_today,
    }
    
    return render(request, 'accounts/dashboard.html', context)


@login_required
def user_list(request):
    """User list view with search and pagination"""
    if not request.user.is_admin():
        messages.error(request, "Sizda bu sahifaga kirish huquqi yo'q!")
        return redirect('admin_dashboard')
    
    # Search and filters
    search_query = request.GET.get('search', '')
    role_filter = request.GET.get('role', '')
    faculty_filter = request.GET.get('faculty', '')
    department_filter = request.GET.get('department', '')
    group_filter = request.GET.get('group', '')
    
    users = User.objects.all().select_related('faculty', 'department').prefetch_related('face_images').order_by('-date_joined')
    
    if search_query:
        users = users.filter(
            Q(username__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(phone__icontains=search_query)
        )
    
    if role_filter:
        users = users.filter(role=role_filter)
    
    if faculty_filter:
        users = users.filter(faculty_id=faculty_filter)
    
    if department_filter:
        users = users.filter(department_id=department_filter)
    
    # Group filter removed - User model no longer has group field
    
    # Pagination
    paginator = Paginator(users, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get filter options
    faculties = Faculty.objects.all()
    departments = Department.objects.all()
    groups = Group.objects.all()
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'role_filter': role_filter,
        'faculty_filter': faculty_filter,
        'department_filter': department_filter,
        'group_filter': group_filter,
        'faculties': faculties,
        'departments': departments,
        'groups': groups,
    }
    
    return render(request, 'accounts/user_list.html', context)


@login_required
def user_create(request):
    """User create view"""
    if not request.user.is_admin():
        messages.error(request, "Sizda user yaratish huquqi yo'q!")
        return redirect('admin_dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        phone = request.POST.get('phone')
        role = request.POST.get('role')
        birth_date = request.POST.get('birth_date')
        faculty_id = request.POST.get('faculty')
        department_id = request.POST.get('department')
        group_id = request.POST.get('group')
        student_status = request.POST.get('student_status')
        enrollment_date = request.POST.get('enrollment_date')
        employment_status = request.POST.get('employment_status')
        employment_date = request.POST.get('employment_date')
        work_start_time = request.POST.get('work_start_time')
        work_end_time = request.POST.get('work_end_time')
        img = request.FILES.get('img')
        
        # Validation
        if User.objects.filter(username=username).exists():
            messages.error(request, "Bu username band!")
            faculties = Faculty.objects.all()
            departments = Department.objects.all()
            return render(request, 'accounts/user_form.html', {
                'action': 'create',
                'faculties': faculties,
                'departments': departments
            })
        
        if email and User.objects.filter(email=email).exists():
            messages.error(request, "Bu email band!")
            faculties = Faculty.objects.all()
            departments = Department.objects.all()
            return render(request, 'accounts/user_form.html', {
                'action': 'create',
                'faculties': faculties,
                'departments': departments
            })
        
        # Create user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            role=role
        )
        
        # Set birth_date
        if birth_date:
            user.birth_date = birth_date
        
        # Set image if uploaded
        if img:
            user.img = img
        
        # Set faculty, department based on role
        if role == 'dean' and faculty_id:
            user.faculty_id = faculty_id
        elif role == 'staff' and department_id:
            user.department_id = department_id
        elif role == 'student' and faculty_id:
            user.faculty_id = faculty_id
            if group_id:
                user.group_id = group_id
            if student_status:
                user.student_status = student_status
            if enrollment_date:
                user.enrollment_date = enrollment_date
        
        # Set employment fields for teacher/staff
        if role in ['teacher', 'staff']:
            if employment_status:
                user.employment_status = employment_status
            if employment_date:
                user.employment_date = employment_date
        
        # Set work time for admin/dean/staff
        if role in ['admin', 'dean', 'staff']:
            if work_start_time:
                user.work_start_time = work_start_time
            if work_end_time:
                user.work_end_time = work_end_time
        
        user.save()
        
        messages.success(request, f"User '{username}' muvaffaqiyatli yaratildi!")
        return redirect('user_list')
    
    # GET request
    faculties = Faculty.objects.all()
    departments = Department.objects.all()
    
    return render(request, 'accounts/user_form.html', {
        'action': 'create',
        'faculties': faculties,
        'departments': departments
    })


@login_required
def user_update(request, user_id):
    """User update view"""
    if not request.user.is_admin():
        messages.error(request, "Sizda user tahrirlash huquqi yo'q!")
        return redirect('admin_dashboard')
    
    user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        phone = request.POST.get('phone')
        role = request.POST.get('role')
        birth_date = request.POST.get('birth_date')
        faculty_id = request.POST.get('faculty')
        department_id = request.POST.get('department')
        group_id = request.POST.get('group')
        student_status = request.POST.get('student_status')
        enrollment_date = request.POST.get('enrollment_date')
        employment_status = request.POST.get('employment_status')
        employment_date = request.POST.get('employment_date')
        work_start_time = request.POST.get('work_start_time')
        work_end_time = request.POST.get('work_end_time')
        img = request.FILES.get('img')
        
        # Validation
        if User.objects.filter(username=username).exclude(id=user_id).exists():
            messages.error(request, "Bu username band!")
            faculties = Faculty.objects.all()
            departments = Department.objects.all()
            return render(request, 'accounts/user_form.html', {
                'user_obj': user,
                'action': 'update',
                'faculties': faculties,
                'departments': departments
            })
        
        if email and User.objects.filter(email=email).exclude(id=user_id).exists():
            messages.error(request, "Bu email band!")
            faculties = Faculty.objects.all()
            departments = Department.objects.all()
            return render(request, 'accounts/user_form.html', {
                'user_obj': user,
                'action': 'update',
                'faculties': faculties,
                'departments': departments
            })
        
        # Update user
        user.username = username
        user.email = email
        user.first_name = first_name
        user.last_name = last_name
        user.phone = phone
        user.role = role
        
        # Update birth_date
        if birth_date:
            user.birth_date = birth_date
        else:
            user.birth_date = None
        
        # Update image if uploaded
        if img:
            user.img = img
        
        # Reset all relations
        user.faculty = None
        user.department = None
        user.group = None
        user.student_status = None
        user.enrollment_date = None
        user.employment_status = None
        user.employment_date = None
        user.work_start_time = None
        user.work_end_time = None
        
        # Set faculty, department based on role
        if role == 'dean' and faculty_id:
            user.faculty_id = faculty_id
        elif role == 'staff' and department_id:
            user.department_id = department_id
        elif role == 'student' and faculty_id:
            user.faculty_id = faculty_id
            if group_id:
                user.group_id = group_id
            if student_status:
                user.student_status = student_status
            if enrollment_date:
                user.enrollment_date = enrollment_date
        # Set employment fields for teacher/staff
        if role in ['teacher', 'staff']:
            if employment_status:
                user.employment_status = employment_status
            if employment_date:
                user.employment_date = employment_date
        
        # Set work time for admin/dean/staff
        if role in ['admin', 'dean', 'staff']:
            if work_start_time:
                user.work_start_time = work_start_time
            if work_end_time:
                user.work_end_time = work_end_time
        
        if password:
            user.set_password(password)
        
        user.save()
        
        messages.success(request, f"User '{username}' muvaffaqiyatli yangilandi!")
        return redirect('user_list')
    
    # GET request
    faculties = Faculty.objects.all()
    departments = Department.objects.all()
    
    return render(request, 'accounts/user_form.html', {
        'user_obj': user,
        'action': 'update',
        'faculties': faculties,
        'departments': departments
    })


@login_required
def user_delete(request, user_id):
    """User delete view"""
    if not request.user.is_admin():
        messages.error(request, "Sizda user o'chirish huquqi yo'q!")
        return redirect('admin_dashboard')
    
    user = get_object_or_404(User, id=user_id)
    
    # Prevent deleting yourself
    if user.id == request.user.id:
        messages.error(request, "Siz o'zingizni o'chira olmaysiz!")
        return redirect('user_list')
    
    if request.method == 'POST':
        username = user.username
        user.delete()
        messages.success(request, f"User '{username}' muvaffaqiyatli o'chirildi!")
        return redirect('user_list')
    
    return render(request, 'accounts/user_delete.html', {'user_obj': user})


# ========================= FACULTY VIEWS =========================

@login_required
def faculty_list(request):
    """Faculty list view"""
    if not request.user.is_admin():
        messages.error(request, "Sizda bu sahifaga kirish huquqi yo'q!")
        return redirect('admin_dashboard')
    
    search_query = request.GET.get('search', '')
    faculties = Faculty.objects.all().order_by('name')
    
    if search_query:
        faculties = faculties.filter(
            Q(name__icontains=search_query) |
            Q(code__icontains=search_query)
        )
    
    paginator = Paginator(faculties, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
    }
    
    return render(request, 'accounts/faculty_list.html', context)


@login_required
def faculty_create(request):
    """Faculty create view"""
    if not request.user.is_admin():
        messages.error(request, "Sizda fakultet yaratish huquqi yo'q!")
        return redirect('admin_dashboard')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        code = request.POST.get('code')
        
        if Faculty.objects.filter(code=code).exists():
            messages.error(request, "Bu kod allaqachon mavjud!")
            return render(request, 'accounts/faculty_form.html', {'action': 'create'})
        
        Faculty.objects.create(name=name, code=code)
        messages.success(request, f"Fakultet '{name}' muvaffaqiyatli yaratildi!")
        return redirect('faculty_list')
    
    return render(request, 'accounts/faculty_form.html', {'action': 'create'})


@login_required
def faculty_update(request, faculty_id):
    """Faculty update view"""
    if not request.user.is_admin():
        messages.error(request, "Sizda fakultet tahrirlash huquqi yo'q!")
        return redirect('admin_dashboard')
    
    faculty = get_object_or_404(Faculty, id=faculty_id)
    
    if request.method == 'POST':
        name = request.POST.get('name')
        code = request.POST.get('code')
        
        if Faculty.objects.filter(code=code).exclude(id=faculty_id).exists():
            messages.error(request, "Bu kod allaqachon mavjud!")
            return render(request, 'accounts/faculty_form.html', {'faculty': faculty, 'action': 'update'})
        
        faculty.name = name
        faculty.code = code
        faculty.save()
        
        messages.success(request, f"Fakultet '{name}' muvaffaqiyatli yangilandi!")
        return redirect('faculty_list')
    
    return render(request, 'accounts/faculty_form.html', {'faculty': faculty, 'action': 'update'})


@login_required
def faculty_delete(request, faculty_id):
    """Faculty delete view"""
    if not request.user.is_admin():
        messages.error(request, "Sizda fakultet o'chirish huquqi yo'q!")
        return redirect('admin_dashboard')
    
    faculty = get_object_or_404(Faculty, id=faculty_id)
    
    if request.method == 'POST':
        name = faculty.name
        faculty.delete()
        messages.success(request, f"Fakultet '{name}' muvaffaqiyatli o'chirildi!")
        return redirect('faculty_list')
    
    return render(request, 'accounts/faculty_delete.html', {'faculty': faculty})


# ========================= DEPARTMENT VIEWS =========================

@login_required
def department_list(request):
    """Department list view"""
    if not request.user.is_admin():
        messages.error(request, "Sizda bu sahifaga kirish huquqi yo'q!")
        return redirect('admin_dashboard')
    
    search_query = request.GET.get('search', '')
    departments = Department.objects.all().order_by('name')
    
    if search_query:
        departments = departments.filter(
            Q(name__icontains=search_query) |
            Q(code__icontains=search_query)
        )
    
    paginator = Paginator(departments, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
    }
    
    return render(request, 'accounts/department_list.html', context)


@login_required
def department_create(request):
    """Department create view"""
    if not request.user.is_admin():
        messages.error(request, "Sizda bo'lim yaratish huquqi yo'q!")
        return redirect('admin_dashboard')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        code = request.POST.get('code')
        
        if Department.objects.filter(code=code).exists():
            messages.error(request, "Bu kod allaqachon mavjud!")
            return render(request, 'accounts/department_form.html', {'action': 'create'})
        
        Department.objects.create(name=name, code=code)
        messages.success(request, f"Bo'lim '{name}' muvaffaqiyatli yaratildi!")
        return redirect('department_list')
    
    return render(request, 'accounts/department_form.html', {'action': 'create'})


@login_required
def department_update(request, department_id):
    """Department update view"""
    if not request.user.is_admin():
        messages.error(request, "Sizda bo'lim tahrirlash huquqi yo'q!")
        return redirect('admin_dashboard')
    
    department = get_object_or_404(Department, id=department_id)
    
    if request.method == 'POST':
        name = request.POST.get('name')
        code = request.POST.get('code')
        
        if Department.objects.filter(code=code).exclude(id=department_id).exists():
            messages.error(request, "Bu kod allaqachon mavjud!")
            return render(request, 'accounts/department_form.html', {'department': department, 'action': 'update'})
        
        department.name = name
        department.code = code
        department.save()
        
        messages.success(request, f"Bo'lim '{name}' muvaffaqiyatli yangilandi!")
        return redirect('department_list')
    
    return render(request, 'accounts/department_form.html', {'department': department, 'action': 'update'})


@login_required
def department_delete(request, department_id):
    """Department delete view"""
    if not request.user.is_admin():
        messages.error(request, "Sizda bo'lim o'chirish huquqi yo'q!")
        return redirect('admin_dashboard')
    
    department = get_object_or_404(Department, id=department_id)
    
    if request.method == 'POST':
        name = department.name
        department.delete()
        messages.success(request, f"Bo'lim '{name}' muvaffaqiyatli o'chirildi!")
        return redirect('department_list')
    
    return render(request, 'accounts/department_delete.html', {'department': department})


# ========================= GROUP VIEWS =========================

@login_required
def group_list(request):
    """Group list view"""
    if not request.user.is_admin():
        messages.error(request, "Sizda bu sahifaga kirish huquqi yo'q!")
        return redirect('admin_dashboard')
    
    search_query = request.GET.get('search', '')
    faculty_filter = request.GET.get('faculty', '')
    groups = Group.objects.select_related('faculty').all().order_by('name')
    
    if search_query:
        groups = groups.filter(
            Q(name__icontains=search_query) |
            Q(code__icontains=search_query)
        )
    
    if faculty_filter:
        groups = groups.filter(faculty_id=faculty_filter)
    
    paginator = Paginator(groups, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    faculties = Faculty.objects.all()
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'faculty_filter': faculty_filter,
        'faculties': faculties,
    }
    
    return render(request, 'accounts/group_list.html', context)


@login_required
def group_create(request):
    """Group create view"""
    if not request.user.is_admin():
        messages.error(request, "Sizda guruh yaratish huquqi yo'q!")
        return redirect('admin_dashboard')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        code = request.POST.get('code')
        faculty_id = request.POST.get('faculty')
        
        if Group.objects.filter(code=code).exists():
            messages.error(request, "Bu kod allaqachon mavjud!")
            faculties = Faculty.objects.all()
            return render(request, 'accounts/group_form.html', {'action': 'create', 'faculties': faculties})
        
        Group.objects.create(name=name, code=code, faculty_id=faculty_id)
        messages.success(request, f"Guruh '{name}' muvaffaqiyatli yaratildi!")
        return redirect('group_list')
    
    faculties = Faculty.objects.all()
    return render(request, 'accounts/group_form.html', {'action': 'create', 'faculties': faculties})


@login_required
def group_update(request, group_id):
    """Group update view"""
    if not request.user.is_admin():
        messages.error(request, "Sizda guruh tahrirlash huquqi yo'q!")
        return redirect('admin_dashboard')
    
    group = get_object_or_404(Group, id=group_id)
    
    if request.method == 'POST':
        name = request.POST.get('name')
        code = request.POST.get('code')
        faculty_id = request.POST.get('faculty')
        
        if Group.objects.filter(code=code).exclude(id=group_id).exists():
            messages.error(request, "Bu kod allaqachon mavjud!")
            faculties = Faculty.objects.all()
            return render(request, 'accounts/group_form.html', {'group': group, 'action': 'update', 'faculties': faculties})
        
        group.name = name
        group.code = code
        group.faculty_id = faculty_id
        group.save()
        
        messages.success(request, f"Guruh '{name}' muvaffaqiyatli yangilandi!")
        return redirect('group_list')
    
    faculties = Faculty.objects.all()
    return render(request, 'accounts/group_form.html', {'group': group, 'action': 'update', 'faculties': faculties})


@login_required
def group_delete(request, group_id):
    """Group delete view"""
    if not request.user.is_admin():
        messages.error(request, "Sizda guruh o'chirish huquqi yo'q!")
        return redirect('admin_dashboard')
    
    group = get_object_or_404(Group, id=group_id)
    
    if request.method == 'POST':
        name = group.name
        group.delete()
        messages.success(request, f"Guruh '{name}' muvaffaqiyatli o'chirildi!")
        return redirect('group_list')
    
    return render(request, 'accounts/group_delete.html', {'group': group})


# ============================
# SUBJECT VIEWS
# ============================

# Create inline formset for SubjectSchedule
SubjectScheduleFormSet = inlineformset_factory(
    Subject, 
    SubjectSchedule, 
    fields=('day_of_week', 'start_time', 'end_time', 'room', 'group', 'is_active'),
    extra=1,
    can_delete=True,
)

@login_required
def subject_list(request):
    """Subject list view"""
    if not request.user.is_admin():
        messages.error(request, "Sizda fanlarni ko'rish huquqi yo'q!")
        return redirect('admin_dashboard')
    
    # Get search query
    search_query = request.GET.get('search', '')
    
    # Filter subjects
    subjects = Subject.objects.select_related('faculty', 'teacher').order_by('faculty', 'name')
    
    if search_query:
        subjects = subjects.filter(
            Q(name__icontains=search_query) | 
            Q(code__icontains=search_query) |
            Q(teacher__first_name__icontains=search_query) |
            Q(teacher__last_name__icontains=search_query)
        )
    
    # Paginate
    paginator = Paginator(subjects, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'subjects': page_obj,
        'search_query': search_query,
    }
    
    return render(request, 'accounts/subject_list.html', context)


@login_required
def subject_create(request):
    """Subject create view"""
    if not request.user.is_admin():
        messages.error(request, "Sizda fan yaratish huquqi yo'q!")
        return redirect('admin_dashboard')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        code = request.POST.get('code')
        credits = request.POST.get('credits', 3)
        faculty_id = request.POST.get('faculty')
        teacher_id = request.POST.get('teacher')
        description = request.POST.get('description', '')
        is_active = request.POST.get('is_active') == 'on'
        
        if Subject.objects.filter(code=code).exists():
            messages.error(request, "Bu fan kodi allaqachon mavjud!")
            return redirect('subject_create')
        
        subject = Subject.objects.create(
            name=name,
            code=code,
            credits=credits,
            faculty_id=faculty_id,
            teacher_id=teacher_id if teacher_id else None,
            description=description,
            is_active=is_active
        )
        
        # Handle schedules
        formset = SubjectScheduleFormSet(request.POST, instance=subject)
        if formset.is_valid():
            formset.save()
            messages.success(request, f"Fan '{name}' muvaffaqiyatli yaratildi!")
            return redirect('subject_list')
        else:
            # Formset not valid, delete the subject and show error
            subject.delete()
            messages.error(request, "Jadval ma'lumotlarida xatolik bor, iltimos tekshiring!")
            return redirect('subject_create')
    
    faculties = Faculty.objects.all()
    teachers = User.objects.filter(role__in=['admin', 'dean', 'teacher', 'staff'])
    groups = Group.objects.all()
    formset = SubjectScheduleFormSet()
    
    context = {
        'action': 'create',
        'faculties': faculties,
        'teachers': teachers,
        'groups': groups,
        'formset': formset,
    }
    
    return render(request, 'accounts/subject_form.html', context)


@login_required
def subject_update(request, subject_id):
    """Subject update view"""
    if not request.user.is_admin():
        messages.error(request, "Sizda fan tahrirlash huquqi yo'q!")
        return redirect('admin_dashboard')
    
    subject = get_object_or_404(Subject, id=subject_id)
    
    if request.method == 'POST':
        name = request.POST.get('name')
        code = request.POST.get('code')
        credits = request.POST.get('credits', 3)
        faculty_id = request.POST.get('faculty')
        teacher_id = request.POST.get('teacher')
        description = request.POST.get('description', '')
        is_active = request.POST.get('is_active') == 'on'
        
        if Subject.objects.filter(code=code).exclude(id=subject_id).exists():
            messages.error(request, "Bu fan kodi allaqachon mavjud!")
            return redirect('subject_update', subject_id=subject_id)
        
        subject.name = name
        subject.code = code
        subject.credits = credits
        subject.faculty_id = faculty_id
        subject.teacher_id = teacher_id if teacher_id else None
        subject.description = description
        subject.is_active = is_active
        subject.save()
        
        # Handle schedules
        formset = SubjectScheduleFormSet(request.POST, instance=subject)
        if formset.is_valid():
            formset.save()
            messages.success(request, f"Fan '{name}' muvaffaqiyatli yangilandi!")
            return redirect('subject_list')
        else:
            messages.error(request, "Jadval ma'lumotlarida xatolik bor, iltimos tekshiring!")
    
    faculties = Faculty.objects.all()
    teachers = User.objects.filter(role__in=['admin', 'dean', 'teacher', 'staff'])
    groups = Group.objects.all()
    formset = SubjectScheduleFormSet(instance=subject)
    
    context = {
        'subject': subject,
        'action': 'update',
        'faculties': faculties,
        'teachers': teachers,
        'groups': groups,
        'formset': formset,
    }
    
    return render(request, 'accounts/subject_form.html', context)


@login_required
def subject_detail(request, subject_id):
    """Subject detail view"""
    if not request.user.is_admin():
        messages.error(request, "Sizda fanni ko'rish huquqi yo'q!")
        return redirect('admin_dashboard')
    
    subject = get_object_or_404(Subject.objects.select_related('faculty', 'teacher').prefetch_related('schedules__group'), id=subject_id)
    
    # Group schedules by day
    schedules_by_day = {}
    for schedule in subject.schedules.filter(is_active=True).order_by('day_of_week', 'start_time'):
        day = schedule.get_day_of_week_display()
        if day not in schedules_by_day:
            schedules_by_day[day] = []
        schedules_by_day[day].append(schedule)
    
    context = {
        'subject': subject,
        'schedules_by_day': schedules_by_day,
    }
    
    return render(request, 'accounts/subject_detail.html', context)


@login_required
def subject_delete(request, subject_id):
    """Subject delete view"""
    if not request.user.is_admin():
        messages.error(request, "Sizda fan o'chirish huquqi yo'q!")
        return redirect('admin_dashboard')
    
    subject = get_object_or_404(Subject, id=subject_id)
    
    if request.method == 'POST':
        name = subject.name
        subject.delete()
        messages.success(request, f"Fan '{name}' muvaffaqiyatli o'chirildi!")
        return redirect('subject_list')
    
    return render(request, 'accounts/subject_delete.html', {'subject': subject})


# ============================
# FACE IMAGE VIEWS (Face Recognition)
# ============================

@login_required
def user_face_images(request, user_id):
    """User face images list view"""
    # Check if user is admin or dean
    if not (request.user.is_admin() or request.user.is_dean()):
        messages.error(request, "Sizda bu sahifaga kirish huquqi yo'q!")
        return redirect('admin_login')
    
    user_obj = get_object_or_404(User, id=user_id)
    
    # If dean, check if student is from their faculty
    if request.user.is_dean():
        if not request.user.faculty:
            messages.error(request, "Sizga fakultet biriktirilmagan!")
            return redirect('dean_dashboard')
        if user_obj.role == 'student' and user_obj.faculty != request.user.faculty:
            messages.error(request, "Siz faqat o'z fakultetigizdagi talabalarning ma'lumotlarini ko'ra olasiz!")
            return redirect('dean_student_list')
    
    face_images = FaceImage.objects.filter(user=user_obj).order_by('-created_at')
    
    context = {
        'user_obj': user_obj,
        'face_images': face_images,
        'is_dean': request.user.is_dean(),
    }
    
    # Use dean template if user is dean
    template = 'accounts/dean_user_face_images.html' if request.user.is_dean() else 'accounts/user_face_images.html'
    return render(request, template, context)


@login_required
def face_image_upload(request, user_id):
    """Face image upload view"""
    # Check if user is admin or dean
    if not (request.user.is_admin() or request.user.is_dean()):
        messages.error(request, "Sizda yuz rasmi qo'shish huquqi yo'q!")
        return redirect('admin_login')
    
    user_obj = get_object_or_404(User, id=user_id)
    
    # If dean, check if student is from their faculty
    if request.user.is_dean():
        if not request.user.faculty:
            messages.error(request, "Sizga fakultet biriktirilmagan!")
            return redirect('dean_dashboard')
        if user_obj.role == 'student' and user_obj.faculty != request.user.faculty:
            messages.error(request, "Siz faqat o'z fakultetigizdagi talabalarning ma'lumotlarini boshqara olasiz!")
            return redirect('dean_student_list')
    
    if request.method == 'POST':
        image = request.FILES.get('image')
        image_data = request.POST.get('image_data')
        
        # Handle camera capture (base64 image)
        if image_data and image_data.startswith('data:image'):
            try:
                # Extract base64 data
                format, imgstr = image_data.split(';base64,')
                ext = format.split('/')[-1]
                
                # Convert base64 to file
                image_file = ContentFile(base64.b64decode(imgstr), name=f'face_{user_obj.id}_{timezone.now().timestamp()}.{ext}')
                
                # Create face image
                face_image = FaceImage.objects.create(
                    user=user_obj,
                    image=image_file,
                    is_verified=False
                )
                
                messages.success(request, f"Yuz rasmi kameradan muvaffaqiyatli qo'shildi! ID: #{face_image.id}")
                return redirect('user_face_images', user_id=user_id)
                
            except Exception as e:
                messages.error(request, f"Rasmni saqlashda xatolik: {str(e)}")
                return redirect('user_face_images', user_id=user_id)
        
        # Handle file upload
        elif image:
            # Create face image
            face_image = FaceImage.objects.create(
                user=user_obj,
                image=image,
                is_verified=False
            )
            
            messages.success(request, f"Yuz rasmi muvaffaqiyatli qo'shildi! ID: #{face_image.id}")
            return redirect('user_face_images', user_id=user_id)
        
        else:
            messages.error(request, "Iltimos, rasm tanlang!")
            return redirect('user_face_images', user_id=user_id)
    
    return redirect('user_face_images', user_id=user_id)


@login_required
def face_image_delete(request, face_id):
    """Face image delete view"""
    # Check if user is admin or dean
    if not (request.user.is_admin() or request.user.is_dean()):
        messages.error(request, "Sizda yuz rasmi o'chirish huquqi yo'q!")
        return redirect('admin_login')
    
    face_image = get_object_or_404(FaceImage, id=face_id)
    user_id = face_image.user.id
    
    # If dean, check if student is from their faculty
    if request.user.is_dean():
        if not request.user.faculty:
            messages.error(request, "Sizga fakultet biriktirilmagan!")
            return redirect('dean_dashboard')
        if face_image.user.role == 'student' and face_image.user.faculty != request.user.faculty:
            messages.error(request, "Siz faqat o'z fakultetigizdagi talabalarning ma'lumotlarini boshqara olasiz!")
            return redirect('dean_student_list')
    
    if request.method == 'POST':
        face_image.delete()
        messages.success(request, "Yuz rasmi muvaffaqiyatli o'chirildi!")
        return redirect('user_face_images', user_id=user_id)
    
    context = {
        'face_image': face_image,
        'is_dean': request.user.is_dean(),
    }
    
    # Use dean template if user is dean
    template = 'accounts/dean_face_image_delete.html' if request.user.is_dean() else 'accounts/face_image_delete.html'
    return render(request, template, context)


@login_required
def face_image_verify(request, face_id):
    """Face image verify/unverify toggle"""
    # Check if user is admin or dean
    if not (request.user.is_admin() or request.user.is_dean()):
        messages.error(request, "Sizda bu huquq yo'q!")
        return redirect('admin_login')
    
    face_image = get_object_or_404(FaceImage, id=face_id)
    
    # If dean, check if student is from their faculty
    if request.user.is_dean():
        if not request.user.faculty:
            messages.error(request, "Sizga fakultet biriktirilmagan!")
            return redirect('dean_dashboard')
        if face_image.user.role == 'student' and face_image.user.faculty != request.user.faculty:
            messages.error(request, "Siz faqat o'z fakultetigizdagi talabalarning ma'lumotlarini boshqara olasiz!")
            return redirect('dean_student_list')
    
    # Check if encoding exists - if not, redirect to generate page
    if not face_image.encoding:
        messages.info(request, "Avval encoding yaratish kerak!")
        return redirect('generate_face_encoding', face_id=face_image.id)
    
    face_image.is_verified = not face_image.is_verified
    face_image.save()
    
    # ArcFace keshni yangilash
    _db_face_cache['timestamp'] = 0
    
    status = "tasdiqlandi" if face_image.is_verified else "tasdiqdan o'tkazilmadi"
    messages.success(request, f"Yuz rasmi {status}!")
    
    return redirect('user_face_images', user_id=face_image.user.id)


@login_required
def generate_face_encoding(request, face_id):
    """Page to generate face encoding using face-api.js"""
    # Check if user is admin or dean
    if not (request.user.is_admin() or request.user.is_dean()):
        messages.error(request, "Sizda bu huquq yo'q!")
        return redirect('admin_login')
    
    face_image = get_object_or_404(FaceImage, id=face_id)
    
    # If dean, check if student is from their faculty
    if request.user.is_dean():
        if not request.user.faculty:
            messages.error(request, "Sizga fakultet biriktirilmagan!")
            return redirect('dean_dashboard')
        if face_image.user.role == 'student' and face_image.user.faculty != request.user.faculty:
            messages.error(request, "Siz faqat o'z fakultetigizdagi talabalarning ma'lumotlarini boshqara olasiz!")
            return redirect('dean_student_list')
    
    context = {
        'face_image': face_image,
        'is_dean': request.user.is_dean(),
    }
    
    # Use dean template if user is dean
    template = 'accounts/dean_generate_face_encoding.html' if request.user.is_dean() else 'accounts/generate_face_encoding.html'
    return render(request, template, context)


def save_face_encoding(request):
    """API: Save face encoding from face-api.js"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            face_id = data.get('face_id')
            encoding = data.get('encoding')
            
            if not face_id or not encoding:
                return JsonResponse({'success': False, 'error': 'Missing required fields'}, status=400)
            
            face_image = FaceImage.objects.get(id=face_id)
            
            # Save encoding as JSON string
            face_image.encoding = json.dumps(encoding)
            face_image.is_verified = True
            face_image.save()
            
            # ArcFace keshni yangilash (yangi yuz qo'shildi)
            _db_face_cache['timestamp'] = 0
            
            return JsonResponse({
                'success': True,
                'message': 'Face encoding saqlandi va tasdiqlandi!'
            })
            
        except FaceImage.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Face image topilmadi'}, status=404)
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=500)
    
    return JsonResponse({'success': False, 'error': 'Invalid method'}, status=405)


# ============================
# ATTENDANCE VIEWS (Face Recognition Landing Page)
# ============================

def attendance_landing(request):
    """Attendance landing page - Face recognition system (Login required)"""
    # Check if user is logged in and is admin
    if not request.user.is_authenticated or not request.user.is_admin():
        messages.error(request, "Davomat tizimiga kirish uchun admin sifatida login qiling!")
        return redirect('admin_login')
    
    # Get today's attendance stats
    today = date.today()
    today_attendances = Attendance.objects.filter(date=today)
    
    total_today = today_attendances.count()
    present_count = today_attendances.filter(status='present').count()
    late_count = today_attendances.filter(status='late').count()
    left_count = today_attendances.filter(check_out_time__isnull=False).count()
    
    # Recent detections (last 10)
    recent_attendances = Attendance.objects.select_related('user').order_by('-check_in_time')[:10]
    
    context = {
        'total_today': total_today,
        'present_count': present_count,
        'late_count': late_count,
        'left_count': left_count,
        'recent_attendances': recent_attendances,
    }
    
    return render(request, 'accounts/attendance_landing_python.html', context)


def get_face_descriptors(request):
    """API: Get all verified face descriptors for face recognition"""
    if request.method == 'GET':
        # Get all verified face images with encodings
        face_images = FaceImage.objects.filter(
            is_verified=True,
            encoding__isnull=False
        ).select_related('user')
        
        descriptors = []
        for face_img in face_images:
            try:
                # Face encoding should be stored as JSON array
                encoding = json.loads(face_img.encoding) if face_img.encoding else None
                if encoding:
                    descriptors.append({
                        'user_id': face_img.user.id,
                        'username': face_img.user.username,
                        'full_name': face_img.user.get_full_name() or face_img.user.username,
                        'role': face_img.user.get_role_display(),
                        'descriptor': encoding
                    })
            except json.JSONDecodeError:
                continue
        
        return JsonResponse({
            'success': True,
            'descriptors': descriptors,
            'count': len(descriptors)
        })
    
    return JsonResponse({'success': False, 'error': 'Invalid method'}, status=405)


def _check_if_late(user, current_time, current_day, today):
    """
    Check if user is late based on their role:
    - Staff/Dean: Check against work_start_time
    - Teacher: Check against SubjectSchedule for today
    - Student: Check against SubjectSchedule for their group today
    """
    from datetime import time as dt_time
    
    # Staff or Dean - check work hours
    if user.role in ['staff', 'dean']:
        if user.work_start_time:
            return current_time > user.work_start_time
        # Default: 9:00 AM
        return current_time > dt_time(9, 0)
    
    # Teacher - check first class schedule for today
    elif user.role == 'teacher':
        # Map Django weekday to our DAY_CHOICES
        day_map = {
            'Monday': 'monday',
            'Tuesday': 'tuesday',
            'Wednesday': 'wednesday',
            'Thursday': 'thursday',
            'Friday': 'friday',
            'Saturday': 'saturday',
            'Sunday': 'sunday'
        }
        day_choice = day_map.get(current_day.capitalize())
        
        if day_choice:
            # Get earliest class for this teacher today
            first_class = SubjectSchedule.objects.filter(
                subject__teacher=user,
                day_of_week=day_choice,
                is_active=True
            ).order_by('start_time').first()
            
            if first_class:
                return current_time > first_class.start_time
        
        # No class today - default to 9:00
        return current_time > dt_time(9, 0)
    
    # Student - check their group schedule for today
    elif user.role == 'student':
        if not user.group:
            return current_time > dt_time(9, 0)
        
        day_map = {
            'Monday': 'monday',
            'Tuesday': 'tuesday',
            'Wednesday': 'wednesday',
            'Thursday': 'thursday',
            'Friday': 'friday',
            'Saturday': 'saturday',
            'Sunday': 'sunday'
        }
        day_choice = day_map.get(current_day.capitalize())
        
        if day_choice:
            # Get earliest class for student's group today
            first_class = SubjectSchedule.objects.filter(
                group=user.group,
                day_of_week=day_choice,
                is_active=True
            ).order_by('start_time').first()
            
            if first_class:
                return current_time > first_class.start_time
        
        # No class today
        return current_time > dt_time(9, 0)
    
    # Admin or other - default
    return current_time > dt_time(9, 0)


def mark_attendance(request):
    """API: Mark attendance when face is recognized - with role-based logic"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            user_id = data.get('user_id')
            action = data.get('action', 'check_in')
            confidence = data.get('confidence', 0.0)
            image_data = data.get('image')
            
            if not user_id:
                return JsonResponse({'success': False, 'error': 'User ID required'}, status=400)
            
            user = get_object_or_404(User, id=user_id)
            today = date.today()
            now = timezone.now()
            current_time = now.time()
            current_day = now.strftime('%A').lower()
            
            # Determine if user is late based on role
            is_late = _check_if_late(user, current_time, current_day, today)
            
            # Handle image
            image_file = None
            if image_data and image_data.startswith('data:image'):
                format, imgstr = image_data.split(';base64,')
                ext = format.split('/')[-1]
                image_file = ContentFile(
                    base64.b64decode(imgstr),
                    name=f'{user.username}_{action}_{now.strftime("%Y%m%d_%H%M%S")}.{ext}'
                )
            
            # Get or create attendance
            attendance, created = Attendance.objects.get_or_create(
                user=user,
                date=today,
                defaults={
                    'check_in_time': now,
                    'status': 'late' if is_late else 'present',
                    'detection_confidence': confidence
                }
            )
            
            # Check-in action
            if action == 'check_in':
                if not created and attendance.check_in_time:
                    return JsonResponse({
                        'success': False,
                        'error': 'Siz allaqachon davomat qildingiz!',
                        'attendance': {
                            'check_in_time': attendance.check_in_time.strftime('%H:%M'),
                        }
                    })
                
                attendance.check_in_time = now
                attendance.status = 'late' if is_late else 'present'
                attendance.detection_confidence = confidence
                if image_file:
                    attendance.check_in_image = image_file
                attendance.save()
                
                # Get stats
                today_attendances = Attendance.objects.filter(date=today)
                stats = {
                    'total': today_attendances.count(),
                    'present': today_attendances.filter(status='present').count(),
                    'late': today_attendances.filter(status='late').count(),
                    'left': today_attendances.filter(check_out_time__isnull=False).count(),
                }
                
                status_msg = "kech qoldingiz ⚠️" if is_late else "o'z vaqtida kelibsiz ✓"
                
                return JsonResponse({
                    'success': True,
                    'message': f"Xush kelibsiz, {user.get_full_name() or user.username}! Siz {status_msg}",
                    'action': 'check_in',
                    'status': attendance.get_status_display(),
                    'is_late': is_late,
                    'time': now.strftime('%H:%M'),
                    'user': {
                        'full_name': user.get_full_name() or user.username,
                        'role': user.get_role_display(),
                        'img_url': user.img.url if user.img else None,
                    },
                    'stats': stats
                })
            
            elif action == 'check_out':
                if not attendance.check_in_time:
                    return JsonResponse({
                        'success': False,
                        'error': 'Avval davomat qilishingiz kerak!'
                    })
                
                if attendance.check_out_time:
                    return JsonResponse({
                        'success': False,
                        'error': 'Siz allaqachon ketish belgisingiz!',
                        'attendance': {
                            'check_out_time': attendance.check_out_time.strftime('%H:%M'),
                        }
                    })
                
                attendance.check_out_time = now
                attendance.status = 'left'
                if image_file:
                    attendance.check_out_image = image_file
                attendance.save()
                
                # Get updated stats for today
                today_attendances = Attendance.objects.filter(date=today)
                stats = {
                    'total': today_attendances.count(),
                    'present': today_attendances.filter(status='present').count(),
                    'late': today_attendances.filter(status='late').count(),
                    'left': today_attendances.filter(check_out_time__isnull=False).count(),
                }
                
                return JsonResponse({
                    'success': True,
                    'message': f"Xayr, {user.get_full_name() or user.username}! Ishlagan vaqt: {attendance.duration}",
                    'action': 'check_out',
                    'duration': attendance.duration,
                    'time': now.strftime('%H:%M'),
                    'user': {
                        'full_name': user.get_full_name() or user.username,
                        'role': user.get_role_display(),
                        'img_url': user.img.url if user.img else None,
                    },
                    'stats': stats
                })
        
        except json.JSONDecodeError:
            return JsonResponse({'success': False, 'error': 'Invalid JSON'}, status=400)
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=500)
    
    return JsonResponse({'success': False, 'error': 'Invalid method'}, status=405)


@login_required
def attendance_list(request):
    """Admin view: Attendance list with filters"""
    if not request.user.is_admin():
        messages.error(request, "Sizda bu sahifaga kirish huquqi yo'q!")
        return redirect('admin_dashboard')
    
    # Filters
    date_filter = request.GET.get('date', '')
    user_filter = request.GET.get('user', '')
    status_filter = request.GET.get('status', '')
    role_filter = request.GET.get('role', '')
    
    attendances = Attendance.objects.select_related('user').order_by('-date', '-check_in_time')
    
    if date_filter:
        attendances = attendances.filter(date=date_filter)
    
    if user_filter:
        attendances = attendances.filter(
            Q(user__username__icontains=user_filter) |
            Q(user__first_name__icontains=user_filter) |
            Q(user__last_name__icontains=user_filter)
        )
    
    if status_filter:
        attendances = attendances.filter(status=status_filter)
    
    if role_filter:
        attendances = attendances.filter(user__role=role_filter)
    
    # Pagination
    paginator = Paginator(attendances, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Stats for today
    today = date.today()
    today_stats = {
        'total': Attendance.objects.filter(date=today).count(),
        'present': Attendance.objects.filter(date=today, status='present').count(),
        'late': Attendance.objects.filter(date=today, status='late').count(),
        'absent': User.objects.exclude(attendances__date=today).count(),
    }
    
    context = {
        'page_obj': page_obj,
        'date_filter': date_filter,
        'user_filter': user_filter,
        'status_filter': status_filter,
        'role_filter': role_filter,
        'today_stats': today_stats,
    }
    
    return render(request, 'accounts/attendance_list.html', context)


def attendance_delete(request, attendance_id):
    """Delete attendance record"""
    if not request.user.is_admin():
        messages.error(request, "Sizda bu huquq yo'q!")
        return redirect('admin_dashboard')
    
    attendance = get_object_or_404(Attendance, id=attendance_id)
    user_name = attendance.user.get_full_name() or attendance.user.username
    attendance_date = attendance.date
    
    attendance.delete()
    
    messages.success(request, f"{user_name} ning {attendance_date} kunidagi davomati o'chirildi!")
    return redirect('attendance_list')


# ========================= DEAN PANEL VIEWS =========================

@login_required
def dean_dashboard(request):
    """Dean dashboard - faqat o'z fakultetining ma'lumotlari"""
    if not request.user.is_dean():
        messages.error(request, "SizdaUniverFaceiga kirish huquqi yo'q!")
        return redirect('admin_login')
    
    if not request.user.faculty:
        messages.error(request, "Sizga fakultet biriktirilmagan!")
        return redirect('admin_login')
    
    faculty = request.user.faculty
    
    # Fakultet bo'yicha statistika
    faculty_groups = Group.objects.filter(faculty=faculty).count()
    faculty_students = User.objects.filter(role='student', faculty=faculty).count()
    faculty_teachers = User.objects.filter(role='teacher', faculty=faculty).count()
    
    # Bugungi davomat statistikasi
    today = date.today()
    students_in_faculty = User.objects.filter(role='student', faculty=faculty)
    
    today_attendance = Attendance.objects.filter(
        user__in=students_in_faculty,
        date=today
    )
    
    total_attendance_today = today_attendance.count()
    present_today = today_attendance.filter(status='present').count()
    late_today = today_attendance.filter(status='late').count()
    absent_today = today_attendance.filter(status='absent').count()
    
    # Oxirgi 7 kunlik davomat statistikasi
    from datetime import timedelta
    week_ago = today - timedelta(days=7)
    
    weekly_attendance = Attendance.objects.filter(
        user__in=students_in_faculty,
        date__gte=week_ago
    ).values('date').annotate(
        total=Count('id'),
        present=Count('id', filter=Q(status='present')),
        late=Count('id', filter=Q(status='late')),
        absent=Count('id', filter=Q(status='absent'))
    ).order_by('date')
    
    # Guruhlar ro'yxati
    groups = Group.objects.filter(faculty=faculty).annotate(
        student_count=Count('user', filter=Q(user__role='student', user__faculty=faculty))
    )[:5]
    
    # So'nggi 5 ta davomat
    recent_attendance = Attendance.objects.filter(
        user__in=students_in_faculty
    ).select_related('user').order_by('-created_at')[:10]
    
    context = {
        'faculty': faculty,
        'faculty_groups': faculty_groups,
        'faculty_students': faculty_students,
        'faculty_teachers': faculty_teachers,
        'total_attendance_today': total_attendance_today,
        'present_today': present_today,
        'late_today': late_today,
        'absent_today': absent_today,
        'groups': groups,
        'recent_attendance': recent_attendance,
        'weekly_attendance': list(weekly_attendance),
    }
    
    return render(request, 'accounts/dean_dashboard.html', context)


@login_required
def dean_group_list(request):
    """Dekan - guruhlar ro'yxati (faqat o'z fakulteti)"""
    if not request.user.is_dean():
        messages.error(request, "Sizda bu sahifaga kirish huquqi yo'q!")
        return redirect('admin_login')
    
    if not request.user.faculty:
        messages.error(request, "Sizga fakultet biriktirilmagan!")
        return redirect('admin_login')
    
    faculty = request.user.faculty
    search_query = request.GET.get('search', '')
    
    groups = Group.objects.filter(faculty=faculty).annotate(
        student_count=Count('user', filter=Q(user__role='student'))
    ).order_by('name')
    
    if search_query:
        groups = groups.filter(
            Q(name__icontains=search_query) |
            Q(code__icontains=search_query)
        )
    
    paginator = Paginator(groups, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'faculty': faculty,
    }
    
    return render(request, 'accounts/dean_group_list.html', context)


@login_required
def dean_group_create(request):
    """Dekan - guruh yaratish (faqat o'z fakultetida)"""
    if not request.user.is_dean():
        messages.error(request, "Sizda guruh yaratish huquqi yo'q!")
        return redirect('admin_login')
    
    if not request.user.faculty:
        messages.error(request, "Sizga fakultet biriktirilmagan!")
        return redirect('admin_login')
    
    faculty = request.user.faculty
    
    if request.method == 'POST':
        name = request.POST.get('name')
        code = request.POST.get('code')
        
        if Group.objects.filter(code=code).exists():
            messages.error(request, "Bu kod allaqachon mavjud!")
            return render(request, 'accounts/dean_group_form.html', {
                'action': 'create',
                'faculty': faculty
            })
        
        Group.objects.create(name=name, code=code, faculty=faculty)
        messages.success(request, f"Guruh '{name}' muvaffaqiyatli yaratildi!")
        return redirect('dean_group_list')
    
    context = {
        'action': 'create',
        'faculty': faculty
    }
    
    return render(request, 'accounts/dean_group_form.html', context)


@login_required
def dean_group_update(request, group_id):
    """Dekan - guruhni tahrirlash (faqat o'z fakultetidagi)"""
    if not request.user.is_dean():
        messages.error(request, "Sizda guruh tahrirlash huquqi yo'q!")
        return redirect('admin_login')
    
    if not request.user.faculty:
        messages.error(request, "Sizga fakultet biriktirilmagan!")
        return redirect('admin_login')
    
    faculty = request.user.faculty
    group = get_object_or_404(Group, id=group_id, faculty=faculty)
    
    if request.method == 'POST':
        name = request.POST.get('name')
        code = request.POST.get('code')
        
        if Group.objects.filter(code=code).exclude(id=group_id).exists():
            messages.error(request, "Bu kod allaqachon mavjud!")
            return render(request, 'accounts/dean_group_form.html', {
                'group': group,
                'action': 'update',
                'faculty': faculty
            })
        
        group.name = name
        group.code = code
        group.save()
        
        messages.success(request, f"Guruh '{name}' muvaffaqiyatli yangilandi!")
        return redirect('dean_group_list')
    
    context = {
        'group': group,
        'action': 'update',
        'faculty': faculty
    }
    
    return render(request, 'accounts/dean_group_form.html', context)


@login_required
def dean_group_delete(request, group_id):
    """Dekan - guruhni o'chirish (faqat o'z fakultetidagi)"""
    if not request.user.is_dean():
        messages.error(request, "Sizda guruh o'chirish huquqi yo'q!")
        return redirect('admin_login')
    
    if not request.user.faculty:
        messages.error(request, "Sizga fakultet biriktirilmagan!")
        return redirect('admin_login')
    
    faculty = request.user.faculty
    group = get_object_or_404(Group, id=group_id, faculty=faculty)
    
    if request.method == 'POST':
        name = group.name
        group.delete()
        messages.success(request, f"Guruh '{name}' muvaffaqiyatli o'chirildi!")
        return redirect('dean_group_list')
    
    context = {
        'group': group,
        'faculty': faculty
    }
    
    return render(request, 'accounts/dean_group_delete.html', context)


@login_required
def dean_student_list(request):
    """Dekan - talabalar ro'yxati (faqat o'z fakulteti)"""
    if not request.user.is_dean():
        messages.error(request, "Sizda bu sahifaga kirish huquqi yo'q!")
        return redirect('admin_login')
    
    if not request.user.faculty:
        messages.error(request, "Sizga fakultet biriktirilmagan!")
        return redirect('admin_login')
    
    faculty = request.user.faculty
    search_query = request.GET.get('search', '')
    group_filter = request.GET.get('group', '')
    
    students = User.objects.filter(
        role='student',
        faculty=faculty
    ).prefetch_related('face_images').order_by('-date_joined')
    
    if search_query:
        students = students.filter(
            Q(username__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(phone__icontains=search_query)
        )
    
    # Group filter removed - User model no longer has group field
    
    paginator = Paginator(students, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    groups = Group.objects.filter(faculty=faculty)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'group_filter': group_filter,
        'groups': groups,
        'faculty': faculty,
    }
    
    return render(request, 'accounts/dean_student_list.html', context)


@login_required
def dean_student_create(request):
    """Dekan - talaba yaratish (faqat o'z fakultetida)"""
    if not request.user.is_dean():
        messages.error(request, "Sizda talaba yaratish huquqi yo'q!")
        return redirect('admin_login')
    
    if not request.user.faculty:
        messages.error(request, "Sizga fakultet biriktirilmagan!")
        return redirect('admin_login')
    
    faculty = request.user.faculty
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        phone = request.POST.get('phone')
        birth_date = request.POST.get('birth_date')
        group_id = request.POST.get('group')
        student_status = request.POST.get('student_status', 'active')
        enrollment_date = request.POST.get('enrollment_date')
        img = request.FILES.get('img')
        
        # Validation
        if User.objects.filter(username=username).exists():
            messages.error(request, "Bu username band!")
            groups = Group.objects.filter(faculty=faculty)
            return render(request, 'accounts/dean_student_form.html', {
                'action': 'create',
                'groups': groups,
                'faculty': faculty
            })
        
        if email and User.objects.filter(email=email).exists():
            messages.error(request, "Bu email band!")
            groups = Group.objects.filter(faculty=faculty)
            return render(request, 'accounts/dean_student_form.html', {
                'action': 'create',
                'groups': groups,
                'faculty': faculty
            })
        
        # Guruhni tekshirish - faqat o'z fakultetining guruhi bo'lishi kerak
        if group_id:
            group = get_object_or_404(Group, id=group_id, faculty=faculty)
        else:
            messages.error(request, "Guruhni tanlang!")
            groups = Group.objects.filter(faculty=faculty)
            return render(request, 'accounts/dean_student_form.html', {
                'action': 'create',
                'groups': groups,
                'faculty': faculty
            })
        
        # Talaba yaratish
        student = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            role='student'
        )
        
        if birth_date:
            student.birth_date = birth_date
        
        if img:
            student.img = img
        
        student.faculty = faculty
        student.group = group
        student.student_status = student_status
        if enrollment_date:
            student.enrollment_date = enrollment_date
        student.save()
        
        messages.success(request, f"Talaba '{username}' muvaffaqiyatli yaratildi!")
        return redirect('dean_student_list')
    
    # GET request
    groups = Group.objects.filter(faculty=faculty)
    
    context = {
        'action': 'create',
        'groups': groups,
        'faculty': faculty
    }
    
    return render(request, 'accounts/dean_student_form.html', context)


@login_required
def dean_student_update(request, student_id):
    """Dekan - talabani tahrirlash (faqat o'z fakultetidagi)"""
    if not request.user.is_dean():
        messages.error(request, "Sizda talaba tahrirlash huquqi yo'q!")
        return redirect('admin_login')
    
    if not request.user.faculty:
        messages.error(request, "Sizga fakultet biriktirilmagan!")
        return redirect('admin_login')
    
    faculty = request.user.faculty
    student = get_object_or_404(User, id=student_id, role='student', faculty=faculty)
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        phone = request.POST.get('phone')
        birth_date = request.POST.get('birth_date')
        group_id = request.POST.get('group')
        student_status = request.POST.get('student_status', 'active')
        enrollment_date = request.POST.get('enrollment_date')
        img = request.FILES.get('img')
        
        # Validation
        if User.objects.filter(username=username).exclude(id=student_id).exists():
            messages.error(request, "Bu username band!")
            groups = Group.objects.filter(faculty=faculty)
            return render(request, 'accounts/dean_student_form.html', {
                'student': student,
                'action': 'update',
                'groups': groups,
                'faculty': faculty
            })
        
        if email and User.objects.filter(email=email).exclude(id=student_id).exists():
            messages.error(request, "Bu email band!")
            groups = Group.objects.filter(faculty=faculty)
            return render(request, 'accounts/dean_student_form.html', {
                'student': student,
                'action': 'update',
                'groups': groups,
                'faculty': faculty
            })
        
        # Guruhni tekshirish
        if group_id:
            group = get_object_or_404(Group, id=group_id, faculty=faculty)
        else:
            messages.error(request, "Guruhni tanlang!")
            groups = Group.objects.filter(faculty=faculty)
            return render(request, 'accounts/dean_student_form.html', {
                'student': student,
                'action': 'update',
                'groups': groups,
                'faculty': faculty
            })
        
        # Update student
        student.username = username
        student.email = email
        student.first_name = first_name
        student.last_name = last_name
        student.phone = phone
        
        if birth_date:
            student.birth_date = birth_date
        else:
            student.birth_date = None
        student.group = group
        student.student_status = student_status
        if enrollment_date:
            student.enrollment_date = enrollment_date
        else:
            student.enrollment_date = None
        
        if img:
            student.img = img
        
        if password:
            student.set_password(password)
        
        student.save()
        
        messages.success(request, f"Talaba '{username}' muvaffaqiyatli yangilandi!")
        return redirect('dean_student_list')
    
    # GET request
    groups = Group.objects.filter(faculty=faculty)
    
    context = {
        'student': student,
        'action': 'update',
        'groups': groups,
        'faculty': faculty
    }
    
    return render(request, 'accounts/dean_student_form.html', context)


@login_required
def dean_student_delete(request, student_id):
    """Dekan - talabani o'chirish (faqat o'z fakultetidagi)"""
    if not request.user.is_dean():
        messages.error(request, "Sizda talaba o'chirish huquqi yo'q!")
        return redirect('admin_login')
    
    if not request.user.faculty:
        messages.error(request, "Sizga fakultet biriktirilmagan!")
        return redirect('admin_login')
    
    faculty = request.user.faculty
    student = get_object_or_404(User, id=student_id, role='student', faculty=faculty)
    
    if request.method == 'POST':
        username = student.username
        student.delete()
        messages.success(request, f"Talaba '{username}' muvaffaqiyatli o'chirildi!")
        return redirect('dean_student_list')
    
    context = {
        'student': student,
        'faculty': faculty
    }
    
    return render(request, 'accounts/dean_student_delete.html', context)


# ============================
# DEAN SUBJECT VIEWS
# ============================

@login_required
def dean_subject_list(request):
    """Dekan - fanlar ro'yxati (faqat o'z fakultetidagi)"""
    if not request.user.is_dean():
        messages.error(request, "Sizda fanlarni ko'rish huquqi yo'q!")
        return redirect('admin_login')
    
    if not request.user.faculty:
        messages.error(request, "Sizga fakultet biriktirilmagan!")
        return redirect('admin_login')
    
    faculty = request.user.faculty
    
    # Get search query
    search_query = request.GET.get('search', '')
    
    # Filter subjects
    subjects = Subject.objects.filter(faculty=faculty).select_related('teacher').order_by('name')
    
    if search_query:
        subjects = subjects.filter(
            Q(name__icontains=search_query) | 
            Q(code__icontains=search_query) |
            Q(teacher__first_name__icontains=search_query) |
            Q(teacher__last_name__icontains=search_query)
        )
    
    # Paginate
    paginator = Paginator(subjects, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'subjects': page_obj,
        'search_query': search_query,
        'faculty': faculty,
    }
    
    return render(request, 'accounts/dean_subject_list.html', context)


@login_required
def dean_subject_create(request):
    """Dekan - fan yaratish (faqat o'z fakultetiga)"""
    if not request.user.is_dean():
        messages.error(request, "Sizda fan yaratish huquqi yo'q!")
        return redirect('admin_login')
    
    if not request.user.faculty:
        messages.error(request, "Sizga fakultet biriktirilmagan!")
        return redirect('admin_login')
    
    faculty = request.user.faculty
    
    if request.method == 'POST':
        name = request.POST.get('name')
        code = request.POST.get('code')
        credits = request.POST.get('credits', 3)
        teacher_id = request.POST.get('teacher')
        description = request.POST.get('description', '')
        is_active = request.POST.get('is_active') == 'on'
        
        if Subject.objects.filter(code=code).exists():
            messages.error(request, "Bu fan kodi allaqachon mavjud!")
            return redirect('dean_subject_create')
        
        subject = Subject.objects.create(
            name=name,
            code=code,
            credits=credits,
            faculty=faculty,
            teacher_id=teacher_id if teacher_id else None,
            description=description,
            is_active=is_active
        )
        
        # Handle schedules
        formset = SubjectScheduleFormSet(request.POST, instance=subject)
        if formset.is_valid():
            formset.save()
            messages.success(request, f"Fan '{name}' muvaffaqiyatli yaratildi!")
            return redirect('dean_subject_list')
        else:
            # Formset not valid, delete the subject and show error
            subject.delete()
            messages.error(request, "Jadval ma'lumotlarida xatolik bor, iltimos tekshiring!")
            return redirect('dean_subject_create')
    
    teachers = User.objects.filter(faculty=faculty, role__in=['admin', 'dean', 'teacher', 'staff'])
    groups = Group.objects.filter(faculty=faculty)
    formset = SubjectScheduleFormSet()
    
    context = {
        'action': 'create',
        'faculty': faculty,
        'teachers': teachers,
        'groups': groups,
        'formset': formset,
    }
    
    return render(request, 'accounts/dean_subject_form.html', context)


@login_required
def dean_subject_update(request, subject_id):
    """Dekan - fanni tahrirlash (faqat o'z fakultetidagi)"""
    if not request.user.is_dean():
        messages.error(request, "Sizda fan tahrirlash huquqi yo'q!")
        return redirect('admin_login')
    
    if not request.user.faculty:
        messages.error(request, "Sizga fakultet biriktirilmagan!")
        return redirect('admin_login')
    
    faculty = request.user.faculty
    subject = get_object_or_404(Subject, id=subject_id, faculty=faculty)
    
    if request.method == 'POST':
        name = request.POST.get('name')
        code = request.POST.get('code')
        credits = request.POST.get('credits', 3)
        teacher_id = request.POST.get('teacher')
        description = request.POST.get('description', '')
        is_active = request.POST.get('is_active') == 'on'
        
        if Subject.objects.filter(code=code).exclude(id=subject_id).exists():
            messages.error(request, "Bu fan kodi allaqachon mavjud!")
            return redirect('dean_subject_update', subject_id=subject_id)
        
        subject.name = name
        subject.code = code
        subject.credits = credits
        subject.teacher_id = teacher_id if teacher_id else None
        subject.description = description
        subject.is_active = is_active
        subject.save()
        
        # Handle schedules
        formset = SubjectScheduleFormSet(request.POST, instance=subject)
        if formset.is_valid():
            formset.save()
            messages.success(request, f"Fan '{name}' muvaffaqiyatli yangilandi!")
            return redirect('dean_subject_list')
        else:
            messages.error(request, "Jadval ma'lumotlarida xatolik bor, iltimos tekshiring!")
    
    teachers = User.objects.filter(faculty=faculty, role__in=['admin', 'dean', 'teacher', 'staff'])
    groups = Group.objects.filter(faculty=faculty)
    formset = SubjectScheduleFormSet(instance=subject)
    
    context = {
        'subject': subject,
        'action': 'update',
        'faculty': faculty,
        'teachers': teachers,
        'groups': groups,
        'formset': formset,
    }
    
    return render(request, 'accounts/dean_subject_form.html', context)


@login_required
def dean_subject_detail(request, subject_id):
    """Dekan - fan ma'lumotlari (faqat o'z fakultetidagi)"""
    if not request.user.is_dean():
        messages.error(request, "Sizda fanni ko'rish huquqi yo'q!")
        return redirect('admin_login')
    
    if not request.user.faculty:
        messages.error(request, "Sizga fakultet biriktirilmagan!")
        return redirect('admin_login')
    
    faculty = request.user.faculty
    subject = get_object_or_404(Subject.objects.select_related('faculty', 'teacher').prefetch_related('schedules__group'), id=subject_id, faculty=faculty)
    
    # Group schedules by day
    schedules_by_day = {}
    for schedule in subject.schedules.filter(is_active=True).order_by('day_of_week', 'start_time'):
        day = schedule.get_day_of_week_display()
        if day not in schedules_by_day:
            schedules_by_day[day] = []
        schedules_by_day[day].append(schedule)
    
    context = {
        'subject': subject,
        'schedules_by_day': schedules_by_day,
        'faculty': faculty,
    }
    
    return render(request, 'accounts/dean_subject_detail.html', context)


@login_required
def dean_subject_delete(request, subject_id):
    """Dekan - fanni o'chirish (faqat o'z fakultetidagi)"""
    if not request.user.is_dean():
        messages.error(request, "Sizda fan o'chirish huquqi yo'q!")
        return redirect('admin_login')
    
    if not request.user.faculty:
        messages.error(request, "Sizga fakultet biriktirilmagan!")
        return redirect('admin_login')
    
    faculty = request.user.faculty
    subject = get_object_or_404(Subject, id=subject_id, faculty=faculty)
    
    if request.method == 'POST':
        name = subject.name
        subject.delete()
        messages.success(request, f"Fan '{name}' muvaffaqiyatli o'chirildi!")
        return redirect('dean_subject_list')
    
    context = {
        'subject': subject,
        'faculty': faculty
    }
    
    return render(request, 'accounts/dean_subject_delete.html', context)


@login_required
def dean_attendance_list(request):
    """Dekan - davomat ro'yxati (faqat o'z fakulteti talabalari)"""
    if not request.user.is_dean():
        messages.error(request, "Sizda bu sahifaga kirish huquqi yo'q!")
        return redirect('admin_login')
    
    if not request.user.faculty:
        messages.error(request, "Sizga fakultet biriktirilmagan!")
        return redirect('admin_login')
    
    faculty = request.user.faculty
    
    # Filters
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    group_filter = request.GET.get('group', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    # Fakultet talabalari
    students_in_faculty = User.objects.filter(role='student', faculty=faculty)
    
    # Davomat
    attendance_records = Attendance.objects.filter(
        user__in=students_in_faculty
    ).select_related('user').order_by('-date', '-created_at')
    
    if search_query:
        attendance_records = attendance_records.filter(
            Q(user__username__icontains=search_query) |
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query)
        )
    
    if status_filter:
        attendance_records = attendance_records.filter(status=status_filter)
    
    # Group filter removed - User model no longer has group field
    
    if date_from:
        attendance_records = attendance_records.filter(date__gte=date_from)
    
    if date_to:
        attendance_records = attendance_records.filter(date__lte=date_to)
    
    # Pagination
    paginator = Paginator(attendance_records, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Filter options
    groups = Group.objects.filter(faculty=faculty)
    
    # Statistics
    total_records = attendance_records.count()
    present_count = attendance_records.filter(status='present').count()
    late_count = attendance_records.filter(status='late').count()
    absent_count = attendance_records.filter(status='absent').count()
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'status_filter': status_filter,
        'group_filter': group_filter,
        'date_from': date_from,
        'date_to': date_to,
        'groups': groups,
        'faculty': faculty,
        'total_records': total_records,
        'present_count': present_count,
        'late_count': late_count,
        'absent_count': absent_count,
    }
    
    return render(request, 'accounts/dean_attendance_list.html', context)


# ============================
# FACE RECOGNITION ENGINE (ArcFace + Embedding Cache)
# ============================

# Konfiguratsiya
RECOGNITION_MODEL = 'ArcFace'
RECOGNITION_DETECTOR = 'opencv'
RECOGNITION_THRESHOLD = 0.55  # ArcFace cosine distance threshold (past = qattiqroq)
CACHE_TTL = 300  # DB embeddinglar keshini yangilash vaqti (5 minut)

# Global kesh
_db_face_cache = {
    'embeddings': {},
    'timestamp': 0,
}


def _get_db_face_embeddings(force_refresh=False):
    """Bazadagi barcha yuz rasmlarining ArcFace embeddinglarini olish (keshdan)"""
    global _db_face_cache
    import numpy as np
    import os

    current_time = time.time()

    # Kesh yangilanishi kerakmi?
    if not force_refresh and _db_face_cache['embeddings'] and \
       (current_time - _db_face_cache['timestamp']) < CACHE_TTL:
        print(f"[FaceCache] Using cached embeddings: {len(_db_face_cache['embeddings'])} users")
        return _db_face_cache['embeddings']

    try:
        from deepface import DeepFace
    except ImportError:
        print("[FaceCache ERROR] DeepFace not installed!")
        return {}

    # DeepFace home sozlash
    deepface_home = os.path.join(settings.MEDIA_ROOT, '.deepface')
    os.makedirs(deepface_home, exist_ok=True)
    os.environ['DEEPFACE_HOME'] = deepface_home

    face_images = FaceImage.objects.filter(
        is_verified=True,
        image__isnull=False
    ).select_related('user')
    
    print(f"[FaceCache] Loading embeddings for {face_images.count()} verified face images...")

    embeddings = {}
    for face_img in face_images:
        try:
            db_image_path = face_img.image.path
            if not os.path.exists(db_image_path):
                continue

            result = DeepFace.represent(
                img_path=db_image_path,
                model_name=RECOGNITION_MODEL,
                detector_backend=RECOGNITION_DETECTOR,
                enforce_detection=False
            )

            if result and len(result) > 0:
                embedding = np.array(result[0]['embedding'], dtype=np.float32)
                user = face_img.user
                user_id = user.id

                if user_id not in embeddings:
                    embeddings[user_id] = {
                        'user': user,
                        'vectors': [],
                    }
                embeddings[user_id]['vectors'].append(embedding)

        except Exception as e:
            print(f"[FaceCache ERROR] Embedding error for {face_img.user.username}: {str(e)}")
            import traceback
            traceback.print_exc()
            continue

    _db_face_cache['embeddings'] = embeddings
    _db_face_cache['timestamp'] = current_time
    
    total_vectors = sum(len(v['vectors']) for v in embeddings.values())
    print(f"[FaceCache SUCCESS] {len(embeddings)} users loaded with {total_vectors} total embeddings")
    
    if len(embeddings) == 0:
        print("[FaceCache WARNING] No embeddings loaded! Check if face images are verified.")
    
    return embeddings


@login_required
def get_groups_by_faculty(request):
    """AJAX: Fakultet bo'yicha guruhlarni olish"""
    faculty_id = request.GET.get('faculty_id')
    if faculty_id:
        groups = Group.objects.filter(faculty_id=faculty_id).values('id', 'name', 'code')
        return JsonResponse({'groups': list(groups)})
    return JsonResponse({'groups': []})


def refresh_face_cache(request):
    """API: ArcFace keshni qayta yuklash"""
    if request.method == 'POST':
        print("[API] Refresh face cache requested")
        _db_face_cache['timestamp'] = 0
        embeddings = _get_db_face_embeddings(force_refresh=True)
        print(f"[API] Cache refreshed: {len(embeddings)} users")
        return JsonResponse({
            'success': True,
            'message': f'{len(embeddings)} foydalanuvchi keshga yuklandi',
            'count': len(embeddings)
        })
    return JsonResponse({'success': False, 'error': 'Invalid method'}, status=405)


def recognize_face_python(request):
    """API: Multi-face recognition system with motion blur detection
    Step 1: OpenCV detects all faces (fast, optimized for moving people)
    Step 2: DeepFace recognizes each face using cached embeddings (efficient batch processing)
    """
    if request.method == 'POST':
        try:
            import cv2
            import numpy as np
            from PIL import Image
            import io
            import os

            data = json.loads(request.body)
            image_data = data.get('image')
            step = data.get('step', 'detect')

            if not image_data:
                return JsonResponse({'success': False, 'error': 'Image data required'}, status=400)

            # Decode base64 image
            if image_data.startswith('data:image'):
                image_data = image_data.split(',')[1]

            image_bytes = base64.b64decode(image_data)
            image = Image.open(io.BytesIO(image_bytes))
            if image.mode != 'RGB':
                image = image.convert('RGB')

            image_np = np.array(image)
            image_bgr = cv2.cvtColor(image_np, cv2.COLOR_RGB2BGR)
            
            # Apply sharpening for better quality (helps with motion blur)
            kernel_sharpening = np.array([[-1,-1,-1], 
                                          [-1, 9,-1],
                                          [-1,-1,-1]])
            image_bgr = cv2.filter2D(image_bgr, -1, kernel_sharpening)

            # ============ STEP 1: DETECT (OpenCV - Optimized) ============
            if step == 'detect':
                face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
                gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
                
                # Apply histogram equalization for better detection
                gray = cv2.equalizeHist(gray)
                
                # Optimized parameters for moving people
                faces = face_cascade.detectMultiScale(
                    gray, 
                    scaleFactor=1.05,      # More sensitive (1.1 -> 1.05)
                    minNeighbors=4,        # Less strict (5 -> 4) for motion
                    minSize=(50, 50),      # Smaller faces too
                    maxSize=(600, 600),    # Larger range
                    flags=cv2.CASCADE_SCALE_IMAGE
                )

                if len(faces) == 0:
                    return JsonResponse({
                        'success': True,
                        'step': 'detect',
                        'faces_found': 0,
                        'faces': []
                    })

                face_list = []
                for (x, y, w, h) in faces:
                    # Calculate blur score (Laplacian variance)
                    face_roi = gray[y:y+h, x:x+w]
                    blur_score = cv2.Laplacian(face_roi, cv2.CV_64F).var()
                    
                    face_list.append({
                        'location': {
                            'left': int(x),
                            'top': int(y),
                            'right': int(x + w),
                            'bottom': int(y + h),
                            'width': int(w),
                            'height': int(h)
                        },
                        'blur_score': float(blur_score),
                        'quality': 'good' if blur_score > 100 else 'fair' if blur_score > 50 else 'poor'
                    })

                return JsonResponse({
                    'success': True,
                    'step': 'detect',
                    'faces_found': len(faces),
                    'faces': face_list
                })

            # ============ STEP 2: RECOGNIZE (DeepFace - Batch Processing) ============
            elif step == 'recognize':
                try:
                    from deepface import DeepFace
                except ImportError:
                    return JsonResponse({
                        'success': False,
                        'error': 'DeepFace kutubxonasi o\'rnatilmagan'
                    }, status=500)

                # DeepFace setup
                deepface_home = os.path.join(settings.MEDIA_ROOT, '.deepface')
                os.makedirs(deepface_home, exist_ok=True)
                os.environ['DEEPFACE_HOME'] = deepface_home

                temp_dir = os.path.join(settings.MEDIA_ROOT, 'temp')
                os.makedirs(temp_dir, exist_ok=True)
                temp_image_path = os.path.join(temp_dir, f'cap_{os.getpid()}_{int(time.time() * 1000)}.jpg')
                cv2.imwrite(temp_image_path, image_bgr, [cv2.IMWRITE_JPEG_QUALITY, 95])

                try:
                    # Get all face embeddings from the image (batch processing)
                    print(f"[Recognition] Processing image with DeepFace...")
                    camera_results = DeepFace.represent(
                        img_path=temp_image_path,
                        model_name=RECOGNITION_MODEL,
                        detector_backend=RECOGNITION_DETECTOR,
                        enforce_detection=False,
                        align=True  # Better alignment for moving faces
                    )
                    
                    print(f"[Recognition] Detected {len(camera_results)} face(s) in the image")
                    
                    if not camera_results:
                        print("[Recognition] No faces detected by DeepFace in the image")
                        return JsonResponse({
                            'success': True,
                            'step': 'recognize',
                            'matched': False,
                            'faces': []
                        })
                    
                    # Get cached DB embeddings
                    db_embeddings = _get_db_face_embeddings()
                    print(f"[Recognition] Loaded {len(db_embeddings)} users from cache for recognition")
                    
                    if not db_embeddings:
                        print("[Recognition ERROR] No verified face images in database!")
                        return JsonResponse({
                            'success': False,
                            'step': 'recognize',
                            'error': 'Bazada tasdiqlangan yuz rasmlari topilmadi'
                        })

                    # Process each detected face (BATCH PROCESSING)
                    detected_faces = []
                    
                    for idx, face_result in enumerate(camera_results):
                        camera_embedding = np.array(face_result['embedding'], dtype=np.float32)
                        face_location = face_result.get('facial_area', {})
                        
                        # Skip if embedding is invalid
                        cam_norm = np.linalg.norm(camera_embedding)
                        if cam_norm == 0:
                            print(f"[Recognition] Face {idx+1}: Invalid embedding (zero norm)")
                            continue
                        
                        # Find best match across all DB embeddings
                        best_match = None
                        best_distance = float('inf')

                        for user_id, user_data in db_embeddings.items():
                            for db_vec in user_data['vectors']:
                                db_norm = np.linalg.norm(db_vec)
                                if db_norm == 0:
                                    continue
                                
                                # Cosine distance
                                similarity = np.dot(camera_embedding, db_vec) / (cam_norm * db_norm)
                                distance = 1.0 - float(similarity)

                                if distance < best_distance:
                                    best_distance = distance
                                    best_match = user_data['user']

                        # Check if match meets threshold
                        if best_match and best_distance < RECOGNITION_THRESHOLD:
                            confidence = max(0.0, 1.0 - best_distance)
                            user = best_match
                            print(f"[Recognition] Face {idx+1} MATCHED: {user.username} (confidence: {confidence:.2%}, distance: {best_distance:.4f})")

                            detected_faces.append({
                                'user_id': user.id,
                                'username': user.username,
                                'full_name': user.get_full_name() or user.username,
                                'role': user.get_role_display(),
                                'img_url': user.img.url if user.img else None,
                                'confidence': float(confidence),
                                'distance': float(best_distance),
                                'location': {
                                    'left': face_location.get('x', 0),
                                    'top': face_location.get('y', 0),
                                    'right': face_location.get('x', 0) + face_location.get('w', 0),
                                    'bottom': face_location.get('y', 0) + face_location.get('h', 0),
                                    'width': face_location.get('w', 0),
                                    'height': face_location.get('h', 0),
                                }
                            })
                        else:
                            if best_match:
                                print(f"[Recognition] Face {idx+1}: Best match {best_match.username} but distance {best_distance:.4f} > threshold {RECOGNITION_THRESHOLD}")
                            else:
                                print(f"[Recognition] Face {idx+1}: No match found")
                    
                    # Return all matched faces
                    if detected_faces:
                        print(f"[Recognition SUCCESS] {len(detected_faces)} / {len(camera_results)} face(s) recognized")
                        return JsonResponse({
                            'success': True,
                            'step': 'recognize',
                            'matched': True,
                            'faces': detected_faces,
                            'count': len(detected_faces),
                            'total_detected': len(camera_results)
                        })
                    else:
                        print(f"[Recognition] No faces matched in database (detected {len(camera_results)} faces)")
                        return JsonResponse({
                            'success': True,
                            'step': 'recognize',
                            'matched': False,
                            'faces': [],
                            'total_detected': len(camera_results)
                        })

                finally:
                    # Clean up temp file
                    try:
                        if os.path.exists(temp_image_path):
                            os.remove(temp_image_path)
                    except:
                        pass

        except Exception as e:
            import traceback
            print(f"Recognition error: {traceback.format_exc()}")
            return JsonResponse({
                'success': False,
                'error': f'Server xatosi: {str(e)}'
            }, status=500)

    return JsonResponse({'success': False, 'error': 'Invalid method'}, status=405)
