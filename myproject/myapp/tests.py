from io import BytesIO

from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.test import override_settings
from django.urls import reverse
from django.contrib.auth.models import User

from .models import StuffFinder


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


class StuffFinderUpdateViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='stufffinder-user',
            password='TestPass123!',
        )
        self.item = StuffFinder.objects.create(
            user=self.user,
            item_name='Blue umbrella',
            category='Accessories',
            location='Entry closet',
            description='Top shelf',
        )
        self.client.force_login(self.user)

    def test_get_prefills_fields_with_existing_item(self):
        response = self.client.get(
            reverse('stufffinder_update', args=[self.item.pk])
        )

        self.assertEqual(response.status_code, 200)
        form = response.context['form']
        self.assertEqual(form['item_name'].value(), 'Blue umbrella')
        self.assertEqual(form['category'].value(), 'Accessories')
        self.assertEqual(form['location'].value(), 'Entry closet')
        self.assertEqual(form['description'].value(), 'Top shelf')


class StuffFinderCreateViewTests(TestCase):
    def setUp(self):
        user = User.objects.create_user(
            username='stufffinder-create-user',
            password='TestPass123!',
        )
        self.client.force_login(user)

    @override_settings(IS_VERCEL=True, CLOUDINARY_CONFIGURED=False)
    def test_image_upload_without_cloudinary_shows_form_error(self):
        image_bytes = BytesIO()
        Image.new('RGB', (1, 1)).save(image_bytes, format='PNG')

        response = self.client.post(
            reverse('stufffinder_create'),
            {
                'item_name': 'Blue umbrella',
                'category': 'Accessories',
                'location': 'Entry closet',
                'description': 'Top shelf',
                'image': SimpleUploadedFile(
                    'umbrella.png',
                    image_bytes.getvalue(),
                    content_type='image/png',
                ),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('image', response.context['form'].errors)
        self.assertEqual(StuffFinder.objects.count(), 0)
