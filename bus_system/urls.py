from django.urls import path
from . import views

urlpatterns = [
    # Authentication
    path('register/student/', views.student_register, name='student_register'),
    path('register/driver/', views.driver_register, name='driver_register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),

    # Profile & Routes
    path('complete-profile/', views.complete_profile, name='complete_profile'),
    path('select-route/', views.select_route, name='select_route'),

    # Payment
    path('make-payment/', views.initiate_payment, name='initiate_payment'),
    path('payment-success/', views.payment_success, name='payment_success'),

    # Driver Features
    path('scan-qr/', views.scan_qr, name='scan_qr'),
    path('update-location/', views.update_location, name='update_location'),

    # Student tracking
    path('tracking/', views.tracking, name='tracking'),
    path('api/bus-location/', views.get_bus_location, name='get_bus_location'),
    path('generate-qr/', views.generate_qr, name='generate_qr'),

    # Admin Features
    path('send-notification/', views.send_notification, name='send_notification'),
    path('notification-history/', views.notification_history, name='notification_history'),

    # Dashboards

    path('', views.home, name='home'),
    path('redirect/', views.redirect_after_login, name='redirect_after_login'),
    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('driver/dashboard/', views.driver_dashboard, name='driver_dashboard'),
    path('dashboard/admin/', views.admin_dashboard, name='admin_dashboard'),

]