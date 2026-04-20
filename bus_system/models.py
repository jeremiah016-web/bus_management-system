from django.db import models
from django.contrib.auth.models import AbstractUser
import qrcode
from io import BytesIO
from django.core.files import File
from PIL import Image


# ✅ Define choices once at the top
ROLE_CHOICES = (
    ('student', 'Student'),
    ('driver', 'Driver'),
    ('admin', 'Admin'),
)


class User(AbstractUser):
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='student'
    )

    def __str__(self):
        return f"{self.username} ({self.role})"
class BusRoute(models.Model):
    route_name = models.CharField(max_length=100)
    start_point = models.CharField(max_length=100)
    end_point = models.CharField(max_length=100)
    stops = models.TextField()  # JSON or comma-separated
    departure_time = models.TimeField()
    arrival_time = models.TimeField()
    fare = models.DecimalField(max_digits=6, decimal_places=2)
    active = models.BooleanField(default=True)

    def __str__(self):
        return self.route_name


class Student(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="student")
    student_id = models.CharField(max_length=20, unique=True)
    phone = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    department = models.CharField(max_length=100, blank=True, null=True)
    year = models.CharField(max_length=10, blank=True, null=True)
    selected_route = models.ForeignKey('BusRoute', null=True, blank=True, on_delete=models.SET_NULL)
    payment_status = models.BooleanField(default=False)
    qr_code = models.ImageField(upload_to='qrcodes/', null=True, blank=True)

    def __str__(self):
        return f"{self.user.username} - {self.student_id}"

    def save(self, *args, **kwargs):
        if self.payment_status and not self.qr_code:
            qr = qrcode.QRCode(box_size=10, border=2)
            qr.add_data(f"{self.student_id}-{self.user.username}")
            qr.make(fit=True)
            qrcode_img = qr.make_image(fill_color="black", back_color="white").convert('RGB')
            canvas = Image.new('RGB', (290, 290), 'white')
            canvas.paste(qrcode_img, (0, 0))
            fname = f'qr_code-{self.user.username}.png'
            buffer = BytesIO()
            canvas.save(buffer, 'PNG')
            self.qr_code.save(fname, File(buffer), save=False)
            canvas.close()
        super().save(*args, **kwargs)

class Driver(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True)
    license_number = models.CharField(max_length=20)
    phone = models.CharField(max_length=15)
    assigned_route = models.ForeignKey(BusRoute, on_delete=models.SET_NULL, null=True)

    def __str__(self):
        return self.user.username


class Payment(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    payment_date = models.DateTimeField(auto_now_add=True)
    transaction_id = models.CharField(max_length=100)
    status = models.BooleanField(default=False)
    razorpay_order_id = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f"{self.student.user.username} - ₹{self.amount}"


class Notification(models.Model):
    recipient = models.ForeignKey(User, on_delete=models.CASCADE)
    message = models.TextField()
    notification_type = models.CharField(max_length=20, choices=[
        ('system', 'System Notification'),
        ('payment', 'Payment Notification'),
        ('route', 'Route Update')
    ])
    created_at = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created_at']
class BusLocation(models.Model):
    route = models.ForeignKey(BusRoute, on_delete=models.CASCADE)
    driver = models.ForeignKey(Driver, on_delete=models.CASCADE)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.route.route_name} - {self.timestamp}"