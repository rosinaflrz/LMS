from django.urls import path, include
from . import views

urlpatterns = [
    path('', views.index, name='home'),
    path('registro/', views.registro, name='registro'),
    path('login/', views.iniciar_sesion, name='login'),
    path('logout/', views.cerrar_sesion, name='logout'),
    path('perfil/', views.perfil, name='perfil'),
    path('activate/<int:user_id>/', views.activate_account, name='activate'),
    
    # AJAX
    path('ajax/courses/', views.list_courses_ajax, name='list_courses_ajax'),
    path('course/<int:course_id>/enroll/', views.enroll_course, name='enroll_course'),
    path('ajax/categories/', views.list_categories_ajax, name='list_categories_ajax'),
    
    # NUEVAS RUTAS
    path('course/<int:course_id>/', views.course_detail, name='course_detail'),
    path('my-courses/', views.my_courses, name='my_courses'),
]