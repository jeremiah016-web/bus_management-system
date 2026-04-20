"""
Run with: python create_demo_users.py
Creates demo users for all three roles: admin, student, driver.
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'college_bus_mgmt.settings')
django.setup()

from bus_system.models import User, Student, Driver, BusRoute

# ── Demo Bus Route (needed for driver & student) ──────────────────────────────
route, _ = BusRoute.objects.get_or_create(
    route_name='Route 1 - Main Campus',
    defaults={
        'start_point': 'City Center',
        'end_point': 'College Campus',
        'stops': 'Stop A, Stop B, Stop C',
        'departure_time': '08:00',
        'arrival_time': '08:45',
        'fare': 150.00,
        'active': True,
    }
)
print(f"[route]   {route.route_name}")

# ── Admin ─────────────────────────────────────────────────────────────────────
admin, created = User.objects.get_or_create(username='admin_demo')
if created or not admin.is_staff:
    admin.set_password('Admin@1234')
    admin.role = 'admin'
    admin.is_staff = True
    admin.is_superuser = True
    admin.email = 'admin@demo.com'
    admin.first_name = 'Admin'
    admin.last_name = 'User'
    admin.save()
    print("[admin]   Created  → username: admin_demo  | password: Admin@1234")
else:
    print("[admin]   Already exists → username: admin_demo")

# ── Student ───────────────────────────────────────────────────────────────────
student_user, created = User.objects.get_or_create(username='student_demo')
if created:
    student_user.set_password('Student@1234')
    student_user.role = 'student'
    student_user.email = 'student@demo.com'
    student_user.first_name = 'Demo'
    student_user.last_name = 'Student'
    student_user.save()
    print("[student] Created  → username: student_demo | password: Student@1234")
else:
    print("[student] Already exists → username: student_demo")

Student.objects.get_or_create(
    user=student_user,
    defaults={
        'student_id': 'STU001',
        'phone': '9876543210',
        'department': 'Computer Science',
        'year': '2',
        'selected_route': route,
        'payment_status': True,
    }
)

# ── Driver ────────────────────────────────────────────────────────────────────
driver_user, created = User.objects.get_or_create(username='driver_demo')
if created:
    driver_user.set_password('Driver@1234')
    driver_user.role = 'driver'
    driver_user.email = 'driver@demo.com'
    driver_user.first_name = 'Demo'
    driver_user.last_name = 'Driver'
    driver_user.save()
    print("[driver]  Created  → username: driver_demo  | password: Driver@1234")
else:
    print("[driver]  Already exists → username: driver_demo")

Driver.objects.get_or_create(
    user=driver_user,
    defaults={
        'license_number': 'DL1234567890',
        'phone': '9123456789',
        'assigned_route': route,
    }
)

print("\n✅ Demo users ready!")
print("─" * 45)
print(f"  Admin   → admin_demo   / Admin@1234")
print(f"  Student → student_demo / Student@1234")
print(f"  Driver  → driver_demo  / Driver@1234")
print("─" * 45)
