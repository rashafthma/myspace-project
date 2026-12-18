from django.test import TestCase
from django.urls import reverse


class RegisterViewTests(TestCase):
    def test_get_displays_registration_form(self):
        response = self.client.get(reverse('register'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Create Your Account')
        self.assertIn('form', response.context)

    def test_invalid_post_displays_form_errors(self):
        response = self.client.post(
            reverse('register'),
            {
                'username': 'newuser',
                'email': 'newuser@example.com',
                'password1': 'StrongPassphrase123!',
                'password2': 'DifferentPassphrase123!',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('password2', response.context['form'].errors)
