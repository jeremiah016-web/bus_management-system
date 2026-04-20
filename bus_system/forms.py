from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model
from .models import Student, Driver   # ✅ import your models

User = get_user_model()


# ------------------------
# Student Registration Form
# ------------------------

class StudentRegistrationForm(UserCreationForm):
    student_id = forms.CharField(max_length=20, required=True)
    phone = forms.CharField(max_length=15, required=False)
    address = forms.CharField(widget=forms.Textarea, required=False)
    department = forms.CharField(max_length=100, required=False)
    year = forms.CharField(max_length=10, required=False)
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'student_id', 'phone', 'address',
                  'department', 'year', 'password1', 'password2']


    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            student = Student.objects.create(
                user=user,
                student_id=self.cleaned_data['student_id'],
                phone=self.cleaned_data['phone'],
                address=self.cleaned_data['address'],
                department=self.cleaned_data['department'],
                year=self.cleaned_data['year']
            )
        return user



# ------------------------
# Driver Registration Form
# ------------------------
class DriverRegistrationForm(UserCreationForm):
    license_number = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'DL1234567890',
            'id': 'licenseNumber'
        }),
        help_text="Enter your driving license number"
    )
    phone = forms.CharField(
        max_length=15,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '+91 98765 43210',
            'id': 'phoneNumber'
        })
    )

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Custom widgets
        self.fields['username'].widget.attrs.update({
            'class': 'form-control', 'placeholder': 'john_doe', 'id': 'username'
        })
        self.fields['email'].widget.attrs.update({
            'class': 'form-control', 'placeholder': 'john@example.com', 'id': 'email'
        })
        self.fields['password1'].widget.attrs.update({
            'class': 'form-control', 'placeholder': '••••••••', 'id': 'password1'
        })
        self.fields['password2'].widget.attrs.update({
            'class': 'form-control', 'placeholder': '••••••••', 'id': 'password2'
        })

        self.fields['password1'].help_text = "Your password must contain at least 8 characters."
        self.fields['password2'].help_text = "Enter the same password again for verification."

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = "driver"   # ✅ set role
        if commit:
            user.save()
            # ✅ create linked Driver profile
            Driver.objects.create(
                user=user,
                license_number=self.cleaned_data['license_number'],
                phone=self.cleaned_data['phone']
            )
        return user


# ------------------------
# Profile Update Forms
# ------------------------
class StudentProfileForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ['student_id', 'phone', 'address', 'department', 'year']


class DriverProfileForm(forms.ModelForm):
    class Meta:
        model = Driver
        fields = ['license_number', 'phone', 'assigned_route']
