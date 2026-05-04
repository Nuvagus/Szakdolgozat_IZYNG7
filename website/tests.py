from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.utils import timezone
from django.urls import reverse
from . import models
import datetime

class EventFilteringTests(TestCase):
    def setUp(self):
        # Create a past event
        self.past_event = models.Event.objects.create(
            name="Past Event",
            description="Old event",
            date=timezone.now() - datetime.timedelta(days=10),
            location="Old Location"
        )
        # Create a future event
        self.future_event = models.Event.objects.create(
            name="Future Event",
            description="New event",
            date=timezone.now() + datetime.timedelta(days=10),
            location="New Location"
        )

    def test_home_shows_upcoming_events_by_default(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.future_event.name)
        self.assertNotContains(response, self.past_event.name)

    def test_home_shows_past_events_with_filter(self):
        response = self.client.get(reverse('home') + '?date_filter=past')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.past_event.name)
        self.assertNotContains(response, self.future_event.name)

class RegistrationLogicTests(TestCase):
    def setUp(self):
        # Create User and Parent
        self.user = User.objects.create_user(username='parent', password='password')
        self.user_profile = models.UserProfile.objects.create(user=self.user, role='parent')
        self.parent = models.Parent.objects.create(
            user=self.user, username='parent', name1='Test', name2='Parent', 
            email='test@example.com', phone_number='123456789'
        )
        # Create Child
        self.child = models.Child.objects.create(
            parent=self.parent, name1='Test', name2='Child', 
            born_at=datetime.date(2010, 1, 1), born_where='City', 
            address='Address', taj_number='123456'
        )
        
        self.client.login(username='parent', password='password')

    def test_cannot_register_for_past_event(self):
        past_event = models.Event.objects.create(
            name="Past Event", description="Desc",
            date=timezone.now() - datetime.timedelta(days=1),
            location="Loc"
        )
        
        response = self.client.post(reverse('register_for_event', args=[past_event.id]), {
            'child_id': self.child.id
        })
        
        # Should redirect back to event detail
        self.assertRedirects(response, reverse('event_detail', args=[past_event.id]))
        
        # Verify no registration created
        self.assertFalse(models.Registration.objects.filter(event=past_event, registered_child=self.child).exists())

    def test_can_register_for_future_event(self):
        future_event = models.Event.objects.create(
            name="Future Event", description="Desc",
            date=timezone.now() + datetime.timedelta(days=1),
            location="Loc"
        )
        
        response = self.client.post(reverse('register_for_event', args=[future_event.id]), {
            'child_id': self.child.id
        })
        
        # Should redirect to registrations list on success
        self.assertRedirects(response, reverse('registrations'))
        
        # Verify registration created
        self.assertTrue(models.Registration.objects.filter(event=future_event, registered_child=self.child).exists())

class GuestRegistrationTests(TestCase):
    def test_guest_registration_creates_entities(self):
        future_event = models.Event.objects.create(
            name="Future Event", description="Desc",
            date=timezone.now() + datetime.timedelta(days=1),
            location="Loc"
        )
        
        data = {
            'parent_name1': 'Guest',
            'parent_name2': 'Parent',
            'email': 'guest@example.com',
            'phone_number': '06201234567',
            'child_name1': 'Guest',
            'child_name2': 'Child',
            'born_at': '2012-01-01',
            'born_where': 'City',
            'address': 'Street 1',
            'taj_number': '987654321',
            'team': ''
        }
        
        response = self.client.post(reverse('guest_registration', args=[future_event.id]), data)
        
        self.assertRedirects(response, reverse('home'))
        
        # Check if Parent, Child, Registration created
        self.assertTrue(models.Parent.objects.filter(email='guest@example.com').exists())
        self.assertTrue(models.Child.objects.filter(taj_number='987654321').exists())
        self.assertTrue(models.Registration.objects.filter(event=future_event).exists())

    def test_guest_cannot_register_past_event(self):
        past_event = models.Event.objects.create(
            name="Past Event", description="Desc",
            date=timezone.now() - datetime.timedelta(days=1),
            location="Loc"
        )
        
        response = self.client.post(reverse('guest_registration', args=[past_event.id]), {})
        self.assertRedirects(response, reverse('event_detail', args=[past_event.id]))

class RoleAccessTests(TestCase):
    def setUp(self):
        # Parent A
        self.user_a = User.objects.create_user(username='parentA', password='password')
        models.UserProfile.objects.create(user=self.user_a, role='parent')
        self.parent_a = models.Parent.objects.create(
            user=self.user_a, username='parentA', name1='A', name2='P', email='a@a.com', phone_number='1'
        )
        self.child_a = models.Child.objects.create(
            parent=self.parent_a, name1='Child', name2='A', born_at='2010-01-01', born_where='X', address='Y', taj_number='1'
        )
        
        # Parent B
        self.user_b = User.objects.create_user(username='parentB', password='password')
        models.UserProfile.objects.create(user=self.user_b, role='parent')
        
        # Event & Registration for A
        self.event = models.Event.objects.create(
            name="Event", description="D", date=timezone.now(), location="L"
        )
        models.Registration.objects.create(event=self.event, parent=self.parent_a, registered_child=self.child_a)

    def test_parent_sees_only_own_registrations(self):
        # Login as B
        self.client.login(username='parentB', password='password')
        response = self.client.get(reverse('registrations'))
        self.assertNotContains(response, "Child A")
        
        # Login as A
        self.client.login(username='parentA', password='password')
        response = self.client.get(reverse('registrations'))
        self.assertContains(response, "Child A")

    def test_campleader_sees_all(self):
        user_admin = User.objects.create_user(username='admin', password='password')
        models.UserProfile.objects.create(user=user_admin, role='camp_leader')
        
        self.client.login(username='admin', password='password')
        response = self.client.get(reverse('registrations'))
        self.assertContains(response, "Child A")