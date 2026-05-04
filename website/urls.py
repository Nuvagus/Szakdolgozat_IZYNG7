from django.urls import path
from . import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('', views.home, name='home'),
    path('events/', views.events_list, name='events_list'),
    path('parent-list/', views.parent_list, name='parent_list'),
    path('children-list/', views.children_list, name='children_list'),
    path('applications/', views.applications, name='applications'),
    path('login/', views.login_user, name='login'),
    path('logout/', views.logout_user, name='logout'),
    path('register/', views.register_user, name='register'),
    path('event/<int:event_id>/', views.event_detail, name='event_detail'),
    path('event/<int:event_id>/register/', views.register_for_event, name='register_for_event'),
    path("event/<int:event_id>/guest-register/", views.guest_registration, name="guest_registration"),
    path('registrations/', views.registrations, name='registrations'),
    path('registration/<int:registration_id>/', views.registration_detail, name='registration_detail'),
    path("add-child/", views.add_child, name="add_child"),
    path("dashboard/", views.camp_dashboard, name="camp_dashboard"),
    path("registration/<int:registration_id>/<str:status>/", views.update_registration_status, name="update_registration_status"),
    path("add-event/", views.add_event, name="add_event"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)