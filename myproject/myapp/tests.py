from io import BytesIO
from unittest.mock import patch

import cloudinary.exceptions
from PIL import Image
from django.conf import settings as django_settings
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from myproject.settings import _normalize_cloudinary_url

from .models import Habit, HabitLog, LinkVault, PersonalInventory, StuffFinder


def _make_png(name='test.png'):
    image_bytes = BytesIO()
    Image.new('RGB', (2, 2)).save(image_bytes, format='PNG')
    return SimpleUploadedFile(name, image_bytes.getvalue(), content_type='image/png')


class SettingsConfigTests(TestCase):
    def test_normalize_cloudinary_url_handles_valid_prefixed_and_invalid(self):
        self.assertEqual(
            _normalize_cloudinary_url('  "cloudinary://123:secret@cloud"  '),
            'cloudinary://123:secret@cloud',
        )
        self.assertEqual(
            _normalize_cloudinary_url('CLOUDINARY_URL=cloudinary://123:secret@cloud'),
            'cloudinary://123:secret@cloud',
        )
        self.assertEqual(
            _normalize_cloudinary_url('cloudinary://<your_api_key>:<your_api_secret>@cloud'),
            '',
        )
        self.assertEqual(_normalize_cloudinary_url('invalid-url'), '')

    def test_auth_and_proxy_settings_configured(self):
        self.assertEqual(django_settings.LOGIN_URL, 'login')
        self.assertEqual(
            django_settings.SECURE_PROXY_SSL_HEADER,
            ('HTTP_X_FORWARDED_PROTO', 'https'),
        )
        self.assertIn('https://*.vercel.app', django_settings.CSRF_TRUSTED_ORIGINS)


class PublicAndAuthViewsTests(TestCase):
    def test_home_page_loads(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Your Life, Organized in One Space')

    def test_protected_view_redirects_to_login_url(self):
        response = self.client.get(reverse('dashboard'))
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('dashboard')}",
        )

    def test_login_invalid_and_valid_with_next_and_logout(self):
        User.objects.create_user(username='alice', password='Password123!')

        bad = self.client.post(
            reverse('login'),
            {'username': 'alice', 'password': 'wrong'},
        )
        self.assertEqual(bad.status_code, 200)
        self.assertContains(bad, 'Invalid username or password.')

        good = self.client.post(
            f"{reverse('login')}?next={reverse('stufffinder_list')}",
            {'username': 'alice', 'password': 'Password123!'},
        )
        self.assertRedirects(good, reverse('stufffinder_list'))

        out = self.client.post(reverse('logout'))
        self.assertRedirects(out, reverse('login'))

    def test_csrf_passes_behind_vercel_https_proxy(self):
        client = Client(
            enforce_csrf_checks=True,
            HTTP_HOST='myspace-project-yvdc.vercel.app',
        )
        get_resp = client.get(reverse('register'))
        csrf_token = get_resp.cookies['csrftoken'].value

        post_resp = client.post(
            reverse('register'),
            {
                'csrfmiddlewaretoken': csrf_token,
                'username': 'proxyuser',
                'email': 'proxy@example.com',
                'password1': 'StrongPassphrase123!',
                'password2': 'StrongPassphrase123!',
            },
            HTTP_ORIGIN='https://myspace-project-yvdc.vercel.app',
            HTTP_X_FORWARDED_PROTO='https',
        )
        self.assertRedirects(post_resp, reverse('dashboard'))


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
        response = self.client.post(
            reverse('stufffinder_create'),
            {
                'item_name': 'Blue umbrella',
                'category': 'Accessories',
                'location': 'Entry closet',
                'description': 'Top shelf',
                'image': _make_png('umbrella.png'),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('image', response.context['form'].errors)
        self.assertEqual(StuffFinder.objects.count(), 0)

    def test_create_with_long_filename_and_error_handling(self):
        long_name = ('a' * 80) + '.png'
        with patch.object(
            StuffFinder,
            'save',
            side_effect=cloudinary.exceptions.Error('Upload failed'),
        ):
            response = self.client.post(
                reverse('stufffinder_create'),
                {
                    'item_name': 'Camera',
                    'category': 'Electronics',
                    'location': 'Desk',
                    'description': 'Drawer',
                    'image': _make_png(long_name),
                },
            )
        self.assertEqual(response.status_code, 200)
        self.assertIn('image', response.context['form'].errors)

        response_ok = self.client.post(
            reverse('stufffinder_create'),
            {
                'item_name': 'Wallet',
                'category': 'Personal',
                'location': 'Pocket',
                'description': 'Black leather',
            },
        )
        self.assertRedirects(response_ok, reverse('stufffinder_list'))
        self.assertEqual(StuffFinder.objects.count(), 1)


class LinkVaultHabitInventoryTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='allfeatures-user',
            password='TestPass123!',
        )
        self.other = User.objects.create_user(
            username='other-user',
            password='TestPass123!',
        )
        self.client.force_login(self.user)

    def test_linkvault_crud_and_isolation(self):
        create_resp = self.client.post(
            reverse('linkvault_create'),
            {
                'title': 'Django Docs',
                'url': 'https://docs.djangoproject.com/',
                'resource_type': 'Docs',
                'category': 'Backend',
                'description': 'Reference',
            },
        )
        self.assertRedirects(create_resp, reverse('linkvault_list'))
        link = LinkVault.objects.get()

        list_resp = self.client.get(reverse('linkvault_list'))
        self.assertContains(list_resp, 'Django Docs')

        upd_resp = self.client.post(
            reverse('linkvault_update', args=[link.pk]),
            {
                'title': 'Django Docs Updated',
                'url': 'https://docs.djangoproject.com/',
                'resource_type': 'Docs',
                'category': 'Backend',
                'description': 'Updated',
            },
        )
        self.assertRedirects(upd_resp, reverse('linkvault_list'))
        link.refresh_from_db()
        self.assertEqual(link.title, 'Django Docs Updated')

        self.client.force_login(self.other)
        self.assertEqual(
            self.client.get(reverse('linkvault_update', args=[link.pk])).status_code,
            404,
        )
        self.client.force_login(self.user)

        del_get = self.client.get(reverse('linkvault_delete', args=[link.pk]))
        self.assertEqual(del_get.status_code, 200)
        del_post = self.client.post(reverse('linkvault_delete', args=[link.pk]))
        self.assertRedirects(del_post, reverse('linkvault_list'))
        self.assertEqual(LinkVault.objects.count(), 0)

    def test_habit_crud_and_complete_with_duplicate_logs(self):
        create_resp = self.client.post(
            reverse('habit_create'),
            {
                'habit_name': 'Read',
                'description': '20 pages',
                'frequency': 'Daily',
                'start_date': '2026-12-18',
                'is_active': 'on',
            },
        )
        self.assertRedirects(create_resp, reverse('habit_list'))
        habit = Habit.objects.get()

        # Simulate duplicate HabitLog rows for today; toggle should not raise MultipleObjectsReturned
        today = timezone.localdate()
        HabitLog.objects.create(habit=habit, date=today, is_completed=False)
        HabitLog.objects.create(habit=habit, date=today, is_completed=False)

        toggle_resp = self.client.post(reverse('habit_complete', args=[habit.pk]))
        self.assertRedirects(toggle_resp, reverse('habit_list'))
        list_resp = self.client.get(reverse('habit_list'))
        self.assertContains(list_resp, 'Completed Today (Undo)')

        del_resp = self.client.post(reverse('habit_delete', args=[habit.pk]))
        self.assertRedirects(del_resp, reverse('habit_list'))
        self.assertEqual(Habit.objects.count(), 0)

    def test_inventory_crud(self):
        create_resp = self.client.post(
            reverse('inventory_create'),
            {
                'product_name': 'Monitor',
                'brand': '',
                'category': 'Tech',
                'description': '27 inch',
                'purchase_date': '2026-01-15',
                'purchase_price': '',
                'warranty_expiry': '',
                'invoice_url': '',
            },
        )
        self.assertRedirects(create_resp, reverse('inventory_list'))
        product = PersonalInventory.objects.get()

        list_resp = self.client.get(reverse('inventory_list'))
        self.assertContains(list_resp, 'Monitor')
        self.assertNotContains(list_resp, 'None')

        upd_resp = self.client.post(
            reverse('inventory_update', args=[product.pk]),
            {
                'product_name': 'Monitor 4K',
                'brand': 'LG',
                'category': 'Tech',
                'description': '27 inch 4K',
                'purchase_date': '2026-01-15',
                'purchase_price': '399.00',
                'warranty_expiry': '2028-01-15',
                'invoice_url': 'https://example.com/invoice',
            },
        )
        self.assertRedirects(upd_resp, reverse('inventory_list'))
        product.refresh_from_db()
        self.assertEqual(product.product_name, 'Monitor 4K')
        self.assertEqual(product.brand, 'LG')

        del_resp = self.client.post(reverse('inventory_delete', args=[product.pk]))
        self.assertRedirects(del_resp, reverse('inventory_list'))
        self.assertEqual(PersonalInventory.objects.count(), 0)
