from django.urls import path
from . import views

urlpatterns = [
    path('', views.admin_login, name='admin_login'),
    path('login/', views.admin_login, name='admin_login'),
    path('logout/', views.admin_logout, name='admin_logout'),
    path('dashboard/', views.admin_dashboard, name='admin_dashboard'),
    
    # User URLs
    path('users/', views.user_list, name='user_list'),
    path('users/create/', views.user_create, name='user_create'),
    path('users/update/<int:user_id>/', views.user_update, name='user_update'),
    path('users/delete/<int:user_id>/', views.user_delete, name='user_delete'),
    
    # Faculty URLs
    path('faculties/', views.faculty_list, name='faculty_list'),
    path('faculties/create/', views.faculty_create, name='faculty_create'),
    path('faculties/update/<int:faculty_id>/', views.faculty_update, name='faculty_update'),
    path('faculties/delete/<int:faculty_id>/', views.faculty_delete, name='faculty_delete'),
    
    # Department URLs
    path('departments/', views.department_list, name='department_list'),
    path('departments/create/', views.department_create, name='department_create'),
    path('departments/update/<int:department_id>/', views.department_update, name='department_update'),
    path('departments/delete/<int:department_id>/', views.department_delete, name='department_delete'),
    
    # Group URLs
    path('groups/', views.group_list, name='group_list'),
    path('groups/create/', views.group_create, name='group_create'),
    path('groups/update/<int:group_id>/', views.group_update, name='group_update'),
    path('groups/delete/<int:group_id>/', views.group_delete, name='group_delete'),
    
    # Subject URLs
    path('subjects/', views.subject_list, name='subject_list'),
    path('subjects/create/', views.subject_create, name='subject_create'),
    path('subjects/<int:subject_id>/', views.subject_detail, name='subject_detail'),
    path('subjects/update/<int:subject_id>/', views.subject_update, name='subject_update'),
    path('subjects/delete/<int:subject_id>/', views.subject_delete, name='subject_delete'),
    
    # Face Image URLs (Face Recognition)
    path('users/<int:user_id>/face-images/', views.user_face_images, name='user_face_images'),
    path('users/<int:user_id>/face-images/upload/', views.face_image_upload, name='face_image_upload'),
    path('face-images/<int:face_id>/delete/', views.face_image_delete, name='face_image_delete'),
    path('face-images/<int:face_id>/verify/', views.face_image_verify, name='face_image_verify'),
    path('face-images/<int:face_id>/generate-encoding/', views.generate_face_encoding, name='generate_face_encoding'),
    path('api/save-face-encoding/', views.save_face_encoding, name='save_face_encoding'),
    
    # Attendance URLs (Public Landing Page & API)
    path('attendance/', views.attendance_landing, name='attendance_landing'),
    path('api/face-descriptors/', views.get_face_descriptors, name='get_face_descriptors'),
    path('api/mark-attendance/', views.mark_attendance, name='mark_attendance'),
    path('api/recognize-face/', views.recognize_face_python, name='recognize_face_python'),
    path('api/refresh-face-cache/', views.refresh_face_cache, name='refresh_face_cache'),
    path('api/groups-by-faculty/', views.get_groups_by_faculty, name='get_groups_by_faculty'),
    path('attendance/list/', views.attendance_list, name='attendance_list'),
    path('attendance/delete/<int:attendance_id>/', views.attendance_delete, name='attendance_delete'),
    
    # Dean Panel URLs
    path('dean/dashboard/', views.dean_dashboard, name='dean_dashboard'),
    path('dean/groups/', views.dean_group_list, name='dean_group_list'),
    path('dean/groups/create/', views.dean_group_create, name='dean_group_create'),
    path('dean/groups/update/<int:group_id>/', views.dean_group_update, name='dean_group_update'),
    path('dean/groups/delete/<int:group_id>/', views.dean_group_delete, name='dean_group_delete'),
    path('dean/students/', views.dean_student_list, name='dean_student_list'),
    path('dean/students/create/', views.dean_student_create, name='dean_student_create'),
    path('dean/students/update/<int:student_id>/', views.dean_student_update, name='dean_student_update'),
    path('dean/students/delete/<int:student_id>/', views.dean_student_delete, name='dean_student_delete'),
    path('dean/subjects/', views.dean_subject_list, name='dean_subject_list'),
    path('dean/subjects/create/', views.dean_subject_create, name='dean_subject_create'),
    path('dean/subjects/<int:subject_id>/', views.dean_subject_detail, name='dean_subject_detail'),
    path('dean/subjects/update/<int:subject_id>/', views.dean_subject_update, name='dean_subject_update'),
    path('dean/subjects/delete/<int:subject_id>/', views.dean_subject_delete, name='dean_subject_delete'),
    path('dean/attendance/', views.dean_attendance_list, name='dean_attendance_list'),

]
