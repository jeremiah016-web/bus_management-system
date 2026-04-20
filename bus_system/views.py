from io import BytesIO
import qrcode

from django.core.exceptions import PermissionDenied
from django.core.files.base import ContentFile
from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Q
from django.conf import settings
from django.core.mail import send_mail

import razorpay

from .models import User, Student, Driver, BusRoute, Payment, BusLocation, Notification
from django.utils import timezone
from .forms import (
    StudentRegistrationForm,
    DriverRegistrationForm,
    StudentProfileForm,
    DriverProfileForm
)


# ------------------------
# Home Page
# ------------------------
def home(request):
    return render(request, 'bus_system/home.html')


# ------------------------
# Utility Role Checks
# ------------------------
def is_student(user):
    return user.role == 'student'


def is_driver(user):
    return user.role == 'driver'


# ------------------------
# Authentication / Registration
# ------------------------

def student_register(request):
    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Registration successful!")
            return redirect('student_dashboard')
    else:
        form = StudentRegistrationForm()

    return render(request, 'bus_system/student_register.html', {'form': form})
def driver_register(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = DriverRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.role = 'driver'
            user.save()
            # ✅ Create driver profile linked to this user
            Driver.objects.create(user=user)
            login(request, user)
            messages.success(request, 'Driver registered successfully!')
            return redirect('driver_dashboard')
    else:
        form = DriverRegistrationForm()

    return render(request, 'bus_system/driver_register.html', {
        'form': form,
        'title': 'Driver Registration'
    })


def user_login(request):
    if request.user.is_authenticated:
        return redirect('redirect_after_login')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)

        if user is not None:
            if user.is_active:
                login(request, user)
                return redirect('redirect_after_login')
            else:
                messages.error(request, 'Account inactive. Contact admin.')
        else:
            messages.error(request, 'Invalid username or password.')

    return render(request, 'bus_system/login.html', {'title': 'Login'})


@login_required
def user_logout(request):
    logout(request)
    messages.info(request, 'Logged out successfully.')
    return redirect('login')


# ------------------------
# Profile Management
# ------------------------
@login_required
def complete_profile(request):
    try:
        if request.user.role == 'student':
            form = StudentProfileForm(request.POST or None, request.FILES or None, instance=request.user.student)
            template = 'bus_system/complete_student_profile.html'
        elif request.user.role == 'driver':
            form = DriverProfileForm(request.POST or None, request.FILES or None, instance=request.user.driver)
            template = 'bus_system/complete_driver_profile.html'
        else:
            return redirect('home')

        if request.method == 'POST' and form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('redirect_after_login')

        return render(request, template, {'form': form})
    except Exception as e:
        messages.error(request, f'Error: {str(e)}')
        return redirect('home')


# ------------------------
# Dashboards
# ------------------------
@login_required
def student_dashboard(request):
    student = getattr(request.user, "student", None)

    if not student:
        # Auto-create profile if missing with unique student_id
        import uuid
        student_id = f"STU{uuid.uuid4().hex[:8].upper()}"
        student = Student.objects.create(
            user=request.user,
            student_id=student_id,
            department="Not set",
            year="1"
        )
        messages.info(request, "We created a student profile for you. Please complete it.")
        return redirect('complete_profile')  # send them to profile completion

    return render(request, "bus_system/student_dashboard.html", {"student": student})

@login_required
def driver_dashboard(request):
    if request.user.role != 'driver':
        return redirect('home')

    driver = request.user.driver
    context = {
        'driver': driver,
        'route': driver.assigned_route,
        'locations': BusLocation.objects.filter(driver=driver).order_by('-timestamp')[:10],
    }
    return render(request, 'bus_system/driver_dashboard.html', context)


@login_required
def admin_dashboard(request):
    if not request.user.is_staff:
        raise PermissionDenied

    context = {
        'total_students': Student.objects.count(),
        'active_drivers': Driver.objects.filter(user__is_active=True).count(),
        'active_routes': BusRoute.objects.filter(active=True).count(),
        'recent_payments': Payment.objects.select_related('student__user').order_by('-payment_date')[:5],
    }
    return render(request, 'bus_system/admin_dashboard.html', context)


# ------------------------
# Student Functions
# ------------------------
@login_required
@user_passes_test(is_student)
def select_route(request):
    student = request.user.student
    routes = BusRoute.objects.filter(active=True)

    if request.method == 'POST':
        route_id = request.POST.get('route_id')
        student.selected_route = BusRoute.objects.get(id=route_id)
        student.save()
        messages.success(request, 'Route selected successfully!')
        return redirect('student_dashboard')

    return render(request, 'bus_system/select_route.html', {
        'routes': routes,
        'current_route': student.selected_route
    })


@login_required
def initiate_payment(request):
    if request.user.role != 'student':
        return redirect('home')

    try:
        if request.method == 'POST':
            amount = 15000  # ₹150.00 in paise
            client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

            payment = client.order.create({
                'amount': amount,
                'currency': 'INR',
                'payment_capture': '1'
            })

            Payment.objects.create(
                student=request.user.student,
                amount=amount / 100,
                transaction_id=payment['id'],
                status=False
            )

            return render(request, 'bus_system/payment.html', {
                'payment': payment,
                'key_id': settings.RAZORPAY_KEY_ID
            })
    except Exception as e:
        messages.error(request, f'Payment error: {str(e)}')

    return redirect('student_dashboard')


def send_payment_reminder():
    students = Student.objects.filter(payment_status=False)
    for student in students:
        send_mail(
            'Payment Reminder',
            'Your bus fee payment is pending.',
            'noreply@collegebus.com',
            [student.user.email],
            fail_silently=False,
        )


@login_required
def payment_success(request):
    payment_id = request.GET.get('payment_id')
    try:
        payment = Payment.objects.get(transaction_id=payment_id)
        payment.status = True
        payment.save()

        # Update student payment status
        student = payment.student
        student.payment_status = True
        student.save()

        # Generate QR code
        if not student.qr_code:
            qr = qrcode.QRCode(box_size=10, border=2)
            qr.add_data(f"{student.student_id}-{student.user.username}")
            qr.make(fit=True)
            qr_img = qr.make_image(fill_color="black", back_color="white").convert('RGB')
            buffer = BytesIO()
            qr_img.save(buffer, format="PNG")
            student.qr_code.save(f'qr_{student.user.username}.png', ContentFile(buffer.getvalue()), save=False)
            student.save()

        messages.success(request, 'Payment successful! Your bus pass is now active.')
        return redirect('student_dashboard')

    except Exception as e:
        messages.error(request, f'Payment verification failed: {str(e)}')
        return redirect('initiate_payment')


# ------------------------
# Driver Functions
# ------------------------
@login_required
@user_passes_test(is_driver)
def scan_qr(request):
    if request.method == 'POST':
        qr_data = request.POST.get('qr_data', '')
        try:
            student_id, username = qr_data.split('-')
            student = Student.objects.get(
                student_id=student_id,
                user__username=username,
                payment_status=True,
                selected_route=request.user.driver.assigned_route
            )
            return JsonResponse({
                'valid': True,
                'name': student.user.get_full_name(),
                'route': student.selected_route.route_name
            })
        except Exception as e:
            return JsonResponse({'valid': False, 'error': str(e)})

    return render(request, 'bus_system/scan_qr.html')


@login_required
@user_passes_test(is_driver)
def update_location(request):
    if request.method == 'POST':
        try:
            lat = float(request.POST.get('lat', 0))
            lng = float(request.POST.get('lng', 0))
            driver = request.user.driver

            if not driver.assigned_route:
                return JsonResponse({'status': 'error', 'message': 'No route assigned'}, status=400)

            BusLocation.objects.create(
                driver=driver,
                route=driver.assigned_route,
                latitude=lat,
                longitude=lng
            )
            return JsonResponse({'status': 'success'})
        except ValueError:
            return JsonResponse({'status': 'error', 'message': 'Invalid coordinates'}, status=400)

    return JsonResponse({'status': 'error'}, status=400)


@login_required
def get_bus_location(request):
    """API: returns latest bus location for the student's selected route."""
    student = getattr(request.user, 'student', None)
    if not student or not student.selected_route:
        return JsonResponse({'found': False, 'message': 'No route selected'})

    loc = BusLocation.objects.filter(
        route=student.selected_route
    ).order_by('-timestamp').first()

    if loc:
        return JsonResponse({
            'found': True,
            'lat': float(loc.latitude),
            'lng': float(loc.longitude),
            'driver': loc.driver.user.get_full_name() or loc.driver.user.username,
            'route': loc.route.route_name,
            'timestamp': loc.timestamp.strftime('%H:%M:%S'),
        })
    return JsonResponse({'found': False, 'message': 'No location data yet'})


@login_required
@user_passes_test(is_student)
def tracking(request):
    student = request.user.student
    return render(request, 'bus_system/tracking.html', {'student': student})


# ------------------------
# Admin Functions
# ------------------------
@login_required
def send_notification(request):
    if not request.user.is_staff:
        raise PermissionDenied

    if request.method == 'POST':
        message = request.POST.get('message', '').strip()
        if message:
            recipients = User.objects.filter(Q(role='student') | Q(role='driver'))

            for user in recipients:
                Notification.objects.create(
                    recipient=user,
                    message=message,
                    notification_type='system'
                )

            messages.success(request, 'Notification sent to all users!')
            return redirect('admin_dashboard')

    return render(request, 'bus_system/send_notification.html')


@login_required
@user_passes_test(lambda u: u.is_staff)
def notification_history(request):
    notifications = Notification.objects.all().order_by('-created_at')[:50]
    return render(request, 'bus_system/notification_history.html', {
        'notifications': notifications
    })


# ------------------------
# Redirect After Login
# ------------------------
@login_required
@user_passes_test(is_student)
def generate_qr(request):
    """Regenerate QR code for a student who has paid."""
    student = request.user.student
    if not student.payment_status:
        messages.error(request, 'Complete payment first to get a QR code.')
        return redirect('student_dashboard')

    # Force regenerate
    student.qr_code.delete(save=False)
    student.qr_code = None

    qr = qrcode.QRCode(box_size=10, border=2)
    qr.add_data(f"{student.student_id}-{student.user.username}")
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white").convert('RGB')
    buffer = BytesIO()
    qr_img.save(buffer, format="PNG")
    student.qr_code.save(f'qr_{student.user.username}.png', ContentFile(buffer.getvalue()), save=False)
    student.save()

    messages.success(request, 'QR code generated successfully!')
    return redirect('student_dashboard')


@login_required
def redirect_after_login(request):
    user = request.user
    if user.role == 'student':
        return redirect('student_dashboard')
    elif user.role == 'driver':
        return redirect('driver_dashboard')
    elif user.role == 'admin' or user.is_staff:
        return redirect('admin_dashboard')
    else:
        return redirect('home')
