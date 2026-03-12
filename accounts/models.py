from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('dean', 'Dekan'),
        ('teacher', "O'qituvchi"),
        ('staff', 'Xodim'),
        ('student', 'Talaba'),
    )
    
    STUDENT_STATUS_CHOICES = (
        ('active', "O'qishda"),
        ('graduated', 'Bitirgan'),
        ('expelled', "O'qishdan chetlashtirilgan"),
        ('academic_leave', 'Akademik ta\'tilda'),
        ('dropout', "O'qishni tashlab ketgan"),
    )
    
    EMPLOYMENT_STATUS_CHOICES = (
        ('active', 'Ishlayapti'),
        ('resigned', 'Ishdan ketgan'),
        ('retired', 'Nafaqaga chiqqan'),
        ('suspended', "To'xtatilgan"),
    )
    
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='admin', verbose_name="Rol")
    phone = models.CharField(max_length=20, blank=True, verbose_name="Telefon")
    birth_date = models.DateField(null=True, blank=True, verbose_name="Tug'ilgan sana")
    img = models.ImageField(upload_to='profile_images/', blank=True, null=True, verbose_name="Profil rasmi")
    faculty = models.ForeignKey('Faculty', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Fakultet")
    department = models.ForeignKey('Department', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Bo'lim")
    group = models.ForeignKey('Group', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Guruh")
    
    # Student status
    student_status = models.CharField(
        max_length=20, 
        choices=STUDENT_STATUS_CHOICES, 
        default='active',
        null=True, 
        blank=True,
        verbose_name="Talaba holati"
    )
    enrollment_date = models.DateField(null=True, blank=True, verbose_name="O'qishga kirgan sana")
    
    # Teacher/Staff employment status
    employment_status = models.CharField(
        max_length=20,
        choices=EMPLOYMENT_STATUS_CHOICES,
        default='active',
        null=True,
        blank=True,
        verbose_name="Ish holati"
    )
    employment_date = models.DateField(null=True, blank=True, verbose_name="Ishga kirgan sana")
    
    # Work schedule for staff/dean
    work_start_time = models.TimeField(null=True, blank=True, verbose_name="Ish boshlanish vaqti")
    work_end_time = models.TimeField(null=True, blank=True, verbose_name="Ish tugash vaqti")
    
    def is_admin(self):
        return self.role == 'admin'

    def is_dean(self):
        return self.role == 'dean'

    def is_teacher(self):
        return self.role == 'teacher'

    def is_staff_member(self):
        return self.role == 'staff'

    def is_student(self):
        return self.role == 'student'
    
    @property
    def age(self):
        """Foydalanuvchining yoshini hisoblash"""
        if self.birth_date:
            from datetime import date
            today = date.today()
            return today.year - self.birth_date.year - ((today.month, today.day) < (self.birth_date.month, self.birth_date.day))
        return None
    
    def get_status_display_text(self):
        """Rolga mos status displayni qaytarish"""
        if self.role == 'student':
            return dict(self.STUDENT_STATUS_CHOICES).get(self.student_status, '') if self.student_status else "O'qishda"
        elif self.role in ['teacher', 'staff']:
            return dict(self.EMPLOYMENT_STATUS_CHOICES).get(self.employment_status, '') if self.employment_status else 'Ishlayapti'
        return ''
    
    @property
    def status_color(self):
        """Status uchun rang"""
        if self.role == 'student':
            colors = {
                'active': 'success',
                'graduated': 'info',
                'expelled': 'danger',
                'academic_leave': 'warning',
                'dropout': 'secondary',
            }
            return colors.get(self.student_status, 'success')
        elif self.role in ['teacher', 'staff']:
            colors = {
                'active': 'success',
                'resigned': 'secondary',
                'retired': 'info',
                'suspended': 'warning',
            }
            return colors.get(self.employment_status, 'success')
        return 'secondary'
    
    @property
    def is_active_member(self):
        """Foydalanuvchi faolmi?"""
        if self.role == 'student':
            return self.student_status == 'active' if self.student_status else True
        elif self.role in ['teacher', 'staff']:
            return self.employment_status == 'active' if self.employment_status else True
        return True

    @property
    def role_display_color(self):
        colors = {
            'admin': 'danger',
            'dean': 'primary',
            'teacher': 'success',
            'staff': 'info',
            'student': 'warning',
        }
        return colors.get(self.role, 'secondary')

    @property
    def role_icon(self):
        icons = {
            'admin': 'bi-shield-lock-fill',
            'dean': 'bi-mortarboard-fill',
            'teacher': 'bi-person-workspace',
            'staff': 'bi-person-badge',
            'student': 'bi-backpack',
        }
        return icons.get(self.role, 'bi-person')

    class Meta:
        verbose_name = 'Foydalanuvchi'
        verbose_name_plural = 'Foydalanuvchilar'



class Department(models.Model):
    name = models.CharField(max_length=100, verbose_name="Bo'lim nomi")
    code = models.CharField(max_length=10, unique=True, verbose_name="Bo'lim kodi")
    
    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name = 'Bo\'lim'
        verbose_name_plural = 'Bo\'limlar'



class Faculty(models.Model):
    name = models.CharField(max_length=100, verbose_name="Fakultet nomi")
    code = models.CharField(max_length=10, unique=True, verbose_name="Fakultet kodi")
     
    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name = 'Fakultet'
        verbose_name_plural = 'Fakultetlar'

class Group(models.Model):
    name = models.CharField(max_length=100, verbose_name="Guruh nomi")
    code = models.CharField(max_length=10, unique=True, verbose_name="Guruh kodi")
    faculty = models.ForeignKey(Faculty, on_delete=models.CASCADE, verbose_name="Fakultet")
    
    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name = 'Guruh'
        verbose_name_plural = 'Guruhlar'


class Subject(models.Model):
    """Fanlar (Darslar)"""
    name = models.CharField(max_length=200, verbose_name="Fan nomi")
    code = models.CharField(max_length=20, unique=True, verbose_name="Fan kodi")
    credits = models.PositiveIntegerField(default=3, verbose_name="Kredit soni")
    faculty = models.ForeignKey(Faculty, on_delete=models.CASCADE, verbose_name="Fakultet")
    teacher = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        limit_choices_to={'role__in': ['admin', 'dean', 'teacher', 'staff']},
        related_name='taught_subjects',
        verbose_name="O'qituvchi"
    )
    description = models.TextField(blank=True, verbose_name="Tavsif")
    is_active = models.BooleanField(default=True, verbose_name="Faol")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Yaratilgan vaqti")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Yangilangan vaqti")
    
    def __str__(self):
        return f"{self.code} - {self.name}"
    
    @property
    def schedule_summary(self):
        """Dars jadvali qisqacha ko'rinishi"""
        schedules = self.schedules.all()
        if not schedules:
            return "Jadval yo'q"
        days = []
        for schedule in schedules:
            days.append(f"{schedule.get_day_of_week_display()}")
        return ", ".join(set(days))
    
    class Meta:
        verbose_name = 'Fan'
        verbose_name_plural = 'Fanlar'
        ordering = ['faculty', 'name']


class SubjectSchedule(models.Model):
    """Fan dars vaqtlari jadvali"""
    DAY_CHOICES = (
        ('monday', 'Dushanba'),
        ('tuesday', 'Seshanba'),
        ('wednesday', 'Chorshanba'),
        ('thursday', 'Payshanba'),
        ('friday', 'Juma'),
        ('saturday', 'Shanba'),
        ('sunday', 'Yakshanba'),
    )
    
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='schedules', verbose_name="Fan")
    day_of_week = models.CharField(max_length=10, choices=DAY_CHOICES, verbose_name="Kun")
    start_time = models.TimeField(verbose_name="Boshlanish vaqti")
    end_time = models.TimeField(verbose_name="Tugash vaqti")
    room = models.CharField(max_length=50, blank=True, verbose_name="Xona")
    group = models.ForeignKey(Group, on_delete=models.CASCADE, null=True, blank=True, verbose_name="Guruh")
    is_active = models.BooleanField(default=True, verbose_name="Faol")
    
    def __str__(self):
        return f"{self.subject.code} - {self.get_day_of_week_display()} {self.start_time.strftime('%H:%M')}-{self.end_time.strftime('%H:%M')}"
    
    @property
    def duration_hours(self):
        """Dars davomiyligi (soatlarda)"""
        from datetime import datetime, timedelta
        dt1 = datetime.combine(datetime.today(), self.start_time)
        dt2 = datetime.combine(datetime.today(), self.end_time)
        duration = dt2 - dt1
        return duration.total_seconds() / 3600
    
    class Meta:
        verbose_name = 'Dars vaqti'
        verbose_name_plural = 'Dars vaqtlari'
        ordering = ['day_of_week', 'start_time']


class FaceImage(models.Model):
    """Face recognition uchun yuz rasmlari"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='face_images', verbose_name="Foydalanuvchi")
    image = models.ImageField(upload_to='face_images/%Y/%m/', verbose_name="Yuz rasmi")
    encoding = models.TextField(blank=True, null=True, verbose_name="Face encoding data")
    is_verified = models.BooleanField(default=False, verbose_name="Tasdiqlangan")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Qo'shilgan vaqti")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Yangilangan vaqti")
    
    def __str__(self):
        return f"{self.user.username} - Face ID #{self.id}"
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Yuz rasmi (Face ID)'
        verbose_name_plural = 'Yuz rasmlari (Face ID)'


class Attendance(models.Model):
    """Davomat tizimi - face recognition orqali avtomatik"""
    STATUS_CHOICES = (
        ('present', 'Keldi'),
        ('absent', 'Kelmadi'),
        ('late', 'Kech qoldi'),
        ('left', 'Ketdi'),
    )
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='attendances', verbose_name="Foydalanuvchi")
    date = models.DateField(auto_now_add=True, verbose_name="Sana")
    check_in_time = models.DateTimeField(null=True, blank=True, verbose_name="Kelgan vaqti")
    check_out_time = models.DateTimeField(null=True, blank=True, verbose_name="Ketgan vaqti")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='present', verbose_name="Holati")
    check_in_image = models.ImageField(upload_to='attendance_images/%Y/%m/%d/', null=True, blank=True, verbose_name="Kelgan paytdagi rasm")
    check_out_image = models.ImageField(upload_to='attendance_images/%Y/%m/%d/', null=True, blank=True, verbose_name="Ketgan paytdagi rasm")
    detection_confidence = models.FloatField(default=0.0, verbose_name="Aniqlash ishonchliligi")
    notes = models.TextField(blank=True, verbose_name="Izohlar")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Yaratilgan vaqti")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Yangilangan vaqti")
    
    class Meta:
        ordering = ['-date', '-check_in_time']
        verbose_name = 'Davomat'
        verbose_name_plural = 'Davomatlar'
        unique_together = ['user', 'date']
    
    def __str__(self):
        return f"{self.user.username} - {self.date} - {self.get_status_display()}"
    
    @property
    def duration(self):
        """Ishlagan vaqt (soat:daqiqa format)"""
        if self.check_in_time and self.check_out_time:
            delta = self.check_out_time - self.check_in_time
            hours = delta.seconds // 3600
            minutes = (delta.seconds % 3600) // 60
            return f"{hours}:{minutes:02d}"
        return "Hali ketmagan"
    
    @property
    def is_late(self):
        """9:00 dan keyin kelgan bo'lsa kech qolgan"""
        if self.check_in_time:
            return self.check_in_time.hour >= 9 and self.check_in_time.minute > 0
        return False
