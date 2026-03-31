from django.test import TestCase
from django.urls import reverse

from users.models import User


class LoginRedirectTests(TestCase):
    def test_staff_user_redirects_to_competition_admin(self):
        password = 'StrongPass123'
        staff_user = User.objects.create_user(
            username='staff1',
            email='staff1@example.com',
            password=password,
            is_staff=True,
        )
        response = self.client.post(
            reverse('users:login'),
            {'username': staff_user.username, 'password': password},
            follow=False,
        )
        self.assertRedirects(response, reverse('competition_admin_dashboard'), fetch_redirect_response=False)

    def test_regular_user_redirects_to_home(self):
        password = 'StrongPass123'
        user = User.objects.create_user(
            username='student1',
            email='student1@example.com',
            password=password,
            is_staff=False,
        )
        response = self.client.post(
            reverse('users:login'),
            {'username': user.username, 'password': password},
            follow=False,
        )
        self.assertRedirects(response, reverse('courses:home'), fetch_redirect_response=False)
