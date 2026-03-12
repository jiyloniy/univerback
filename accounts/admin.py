from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Faculty, Department, Group, Subject, SubjectSchedule, FaceImage, Attendance


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'role', 'first_name', 'last_name', 'is_staff')
    list_filter = ('role', 'is_staff', 'is_superuser', 'is_active')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'phone')
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Qo\'shimcha ma\'lumotlar', {'fields': ('role', 'phone', 'img', 'faculty', 'department', 'group')}),
    )
    
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Qo\'shimcha ma\'lumotlar', {'fields': ('role', 'phone', 'img', 'faculty', 'department', 'group')}),
    )


@admin.register(Faculty)
class FacultyAdmin(admin.ModelAdmin):
    list_display = ('name', 'code')
    search_fields = ('name', 'code')


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'code')
    search_fields = ('name', 'code')


@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'faculty')
    list_filter = ('faculty',)
    search_fields = ('name', 'code')


class SubjectScheduleInline(admin.TabularInline):
    model = SubjectSchedule
    extra = 1
    fields = ('day_of_week', 'start_time', 'end_time', 'room', 'group')


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'credits', 'teacher', 'faculty', 'schedule_summary')
    list_filter = ('faculty', 'credits')
    search_fields = ('name', 'code', 'teacher__first_name', 'teacher__last_name')
    inlines = [SubjectScheduleInline]
    
    fieldsets = (
        ('Asosiy ma\'lumotlar', {
            'fields': ('name', 'code', 'credits')
        }),
        ('O\'qituvchi va fakultet', {
            'fields': ('teacher', 'faculty')
        }),
        ('Tavsif', {
            'fields': ('description',),
            'classes': ('collapse',)
        }),
    )


@admin.register(SubjectSchedule)
class SubjectScheduleAdmin(admin.ModelAdmin):
    list_display = ('subject', 'day_of_week', 'start_time', 'end_time', 'room', 'group', 'duration_hours')
    list_filter = ('day_of_week', 'subject__faculty')
    search_fields = ('subject__name', 'subject__code', 'room', 'group__name')
    
    fieldsets = (
        ('Fan va guruh', {
            'fields': ('subject', 'group')
        }),
        ('Vaqt', {
            'fields': ('day_of_week', 'start_time', 'end_time')
        }),
        ('Xona', {
            'fields': ('room',)
        }),
    )


@admin.register(FaceImage)
class FaceImageAdmin(admin.ModelAdmin):
    list_display = ('user', 'is_verified', 'created_at')
    list_filter = ('is_verified', 'created_at', 'user__role')
    search_fields = ('user__username', 'user__first_name', 'user__last_name')
    readonly_fields = ('created_at', 'updated_at', 'encoding')
    
    fieldsets = (
        ('Asosiy ma\'lumotlar', {
            'fields': ('user', 'image', 'is_verified')
        }),
        ('Face Recognition Data', {
            'fields': ('encoding',),
            'classes': ('collapse',)
        }),
        ('Vaqt', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('user', 'date', 'status', 'check_in_time', 'check_out_time', 'duration_display', 'detection_confidence')
    list_filter = ('status', 'date', 'user__role', 'user__faculty', 'user__department')
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'notes')
    readonly_fields = ('created_at', 'updated_at', 'detection_confidence', 'duration_display')
    date_hierarchy = 'date'
    
    fieldsets = (
        ('Foydalanuvchi ma\'lumotlari', {
            'fields': ('user', 'date', 'status')
        }),
        ('Vaqt ma\'lumotlari', {
            'fields': ('check_in_time', 'check_out_time', 'duration_display')
        }),
        ('Rasmlar', {
            'fields': ('check_in_image', 'check_out_image')
        }),
        ('Qo\'shimcha ma\'lumotlar', {
            'fields': ('detection_confidence', 'notes')
        }),
        ('Tizim ma\'lumotlari', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def duration_display(self, obj):
        return obj.duration
    duration_display.short_description = 'Ishlagan vaqt'
