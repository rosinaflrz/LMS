from django.shortcuts import get_object_or_404, redirect
from rest_framework import viewsets, permissions
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from .forms import RegistroForm
from django.http import JsonResponse
from django.views.decorators.http import require_POST 
from django.core.mail import send_mail
from django.conf import settings

from .models import (
    Profile, Category, Course, Lesson, Enrollment,
    LessonProgress, CourseReview
)
from .serializers import (
    UserSerializer, ProfileSerializer, CategorySerializer, CourseSerializer,
    LessonSerializer, EnrollmentSerializer, LessonProgressSerializer, CourseReviewSerializer
)


def registro(request):
    if request.method == 'POST':
        form = RegistroForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.is_active = False
            user.save()
            messages.success(
                request, 'Registro exitoso, revisa tu correo para activar.')
            return redirect('login')
    else:
        form = RegistroForm()
    return render(request, 'usuarios/registro.html', {'form': form})


def iniciar_sesion(request):
    google_provider_enabled = False
    try:
        from allauth.socialaccount.models import SocialApp
        google_provider_enabled = SocialApp.objects.filter(
            provider='google').exists()
    except Exception:
        google_provider_enabled = False

    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('perfil')
        else:
            messages.error(request, 'Credenciales incorrectas')
            return redirect('home')
    return render(request, 'usuarios/login.html', {'google_provider_enabled': google_provider_enabled})


@login_required
def perfil(request):
    return render(request, 'usuarios/perfil.html')


def cerrar_sesion(request):
    logout(request)
    return redirect('home')


def index(request):
    courses = Course.objects.filter(
        status='published').order_by('-created_at')[:20]
    return render(request, 'index.html', {'courses': courses})

@login_required
@require_POST  # Solo permite métodos POST
def enroll_course(request, course_id):
    """Enroll the current user in a course using AJAX"""
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.headers.get('Content-Type') == 'application/json'

    course = get_object_or_404(Course, id=course_id, status='published')
    
    enrollment, created = Enrollment.objects.get_or_create(
        student=request.user,
        course=course,
        defaults={'status': 'active'}
    )
    
    if is_ajax:
        if created:
            return JsonResponse({
                'status': 'success', 
                'message': f'¡Te has inscrito correctamente en {course.title}!',
                'course_id': course.id
            })
        else:
            return JsonResponse({
                'status': 'info', 
                'message': f'Ya estabas inscrito en {course.title}',
                'course_id': course.id
            })

    if created:
        messages.success(request, f'Te has inscrito exitosamente en {course.title}')
    else:
        messages.info(request, f'Ya estabas inscrito en {course.title}')
    
    return redirect('home')


class UserViewSet(viewsets.ModelViewSet):
    """ViewSet for User model"""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['is_active', 'is_staff']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    ordering_fields = ['username', 'email', 'date_joined']
    ordering = ['username']


class ProfileViewSet(viewsets.ModelViewSet):
    """ViewSet for Profile model"""
    queryset = Profile.objects.all()
    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['is_instructor']
    search_fields = ['user__username', 'bio']
    ordering_fields = ['created_at']
    ordering = ['-created_at']


class CategoryViewSet(viewsets.ModelViewSet):
    """Categorias para los cursos ofrecidos"""
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            perms = [IsAuthenticated]
        else:
            perms = [IsAuthenticatedOrReadOnly]
        return [p() for p in perms]

    def destroy(self, request, *args, **kwargs):
        if not request.user or not request.user.is_authenticated:
            from rest_framework.response import Response
            return Response(status=403)
        return super().destroy(request, *args, **kwargs)
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ['name']
    ordering_fields = ['name']
    ordering = ['name']


class CourseViewSet(viewsets.ModelViewSet):
    """ViewSet for Course model"""
    queryset = Course.objects.all()
    serializer_class = CourseSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['difficulty', 'status', 'category', 'instructor']
    search_fields = ['title', 'description']
    ordering_fields = ['title', 'created_at', 'price']
    ordering = ['-created_at']

    def perform_create(self, serializer):
        serializer.save(instructor=self.request.user)


class LessonViewSet(viewsets.ModelViewSet):
    """ViewSet for Lesson model"""
    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['course', 'lesson_type', 'is_published']
    search_fields = ['title', 'description']
    ordering_fields = ['order', 'title', 'created_at']
    ordering = ['course', 'order']


class EnrollmentViewSet(viewsets.ModelViewSet):
    """ViewSet for Enrollment model"""
    queryset = Enrollment.objects.all()
    serializer_class = EnrollmentSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['status', 'course', 'student']
    search_fields = ['course__title']
    ordering_fields = ['enrolled_at']
    ordering = ['-enrolled_at']

    def perform_create(self, serializer):
        serializer.save(student=self.request.user)


class CourseReviewViewSet(viewsets.ModelViewSet):
    """ViewSet for CourseReview model"""
    queryset = CourseReview.objects.all()
    serializer_class = CourseReviewSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['course', 'rating']
    search_fields = ['comment']
    ordering_fields = ['created_at', 'rating']
    ordering = ['-created_at']

    def perform_create(self, serializer):
        serializer.save(student=self.request.user)


class LessonProgressViewSet(viewsets.ModelViewSet):
    """ViewSet for LessonProgress model"""
    queryset = LessonProgress.objects.all()
    serializer_class = LessonProgressSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['student', 'lesson', 'is_completed']
    search_fields = ['lesson__title']
    ordering_fields = ['completed_at', 'created_at']
    ordering = ['-created_at']

    def perform_create(self, serializer):
        serializer.save(student=self.request.user)


def activate_account(request, user_id):
    user = get_object_or_404(User, pk=user_id)
    user.is_active = True
    user.save()
    return redirect('login')


def list_courses_ajax(request):
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' and request.method == 'GET':
        courses = list(Course.objects.all().values(
            'id', 'title', 'description'))
        return JsonResponse({'courses': courses})
    return JsonResponse({'error': 'bad request'}, status=400)


def course_detail(request, course_id):
    """Vista para ver los detalles de un curso"""
    course = get_object_or_404(Course, id=course_id)
    
    is_enrolled = False
    if request.user.is_authenticated:
        is_enrolled = Enrollment.objects.filter(
            student=request.user, 
            course=course,
            status='active'
        ).exists()
        
    return render(request, 'course_detail.html', {
        'course': course, 
        'is_enrolled': is_enrolled
    })

@login_required
def my_courses(request):
    enrollments = Enrollment.objects.filter(
        student=request.user
    ).select_related('course').order_by('-enrolled_at')
    
    return render(request, 'my_courses.html', {'enrollments': enrollments})

def list_categories_ajax(request):
    if request.method == 'GET':
        categories = list(Category.objects.all().values('id', 'name', 'description'))
        
        return JsonResponse({'categories': categories}, safe=False)
    
    return JsonResponse({'error': 'Método no permitido'}, status=405)

def registro(request):
    if request.method == 'POST':
        form = RegistroForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            
            user.is_active = False 
            user.save()
            
            try:
                domain = request.META['HTTP_HOST']
                
                activation_link = f"http://{domain}/activate/{user.id}/"
                
                subject = "¡Bienvenida/o a LMS! Activa tu cuenta"
                message = (
                    f"Hola {user.first_name or user.username},\n\n"
                    f"Gracias por registrarte en nuestra plataforma.\n"
                    f"Para activar tu cuenta y comenzar a aprender, por favor haz clic en el siguiente enlace:\n\n"
                    f"{activation_link}\n\n"
                    f"Si no solicitaste este registro, ignora este mensaje."
                )
                from_email = settings.EMAIL_HOST_USER
                recipient_list = [user.email]
                
                send_mail(subject, message, from_email, recipient_list, fail_silently=False)
                
                messages.success(request, f'Registro exitoso. Hemos enviado un correo a {user.email} para activar tu cuenta.')
                
            except Exception as e:
                messages.error(request, f'Error al enviar correo: {e}')
                print(f"Error envío correo: {e}")

            return redirect('login')
    else:
        form = RegistroForm()
    return render(request, 'usuarios/registro.html', {'form': form})

