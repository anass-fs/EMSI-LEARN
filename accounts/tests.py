from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


User = get_user_model()


class DashboardAccessTests(TestCase):
	def setUp(self):
		self.student = User.objects.create_user(
			username='student1',
			email='student1@example.com',
			password='pass12345',
			role='ETUDIANT',
		)
		self.admin = User.objects.create_user(
			username='admin1',
			email='admin1@example.com',
			password='pass12345',
			role='ADMIN',
		)

	def test_student_dashboard_requires_login(self):
		response = self.client.get(reverse('student_dashboard'))

		self.assertEqual(response.status_code, 302)
		self.assertIn(reverse('login'), response.url)

	def test_student_dashboard_requires_fresh_login_even_with_session(self):
		self.client.login(username='student1', password='pass12345')

		response = self.client.get(reverse('student_dashboard'))

		self.assertEqual(response.status_code, 302)
		self.assertIn(reverse('login'), response.url)

	def test_student_dashboard_is_available_after_login_form_submission(self):
		self.client.post(reverse('login'), {
			'username': 'student1',
			'password': 'pass12345',
			'role': 'ETUDIANT',
		})

		response = self.client.get(reverse('student_dashboard'))

		self.assertEqual(response.status_code, 200)

	def test_dashboard_access_persists_when_navigating_from_other_pages(self):
		self.client.post(reverse('login'), {
			'username': 'student1',
			'password': 'pass12345',
			'role': 'ETUDIANT',
		})

		# Accès au courses régénère le flag
		self.client.get(reverse('course_list'))
		# Accès au dashboard fonctionne et invalide le flag
		first_response = self.client.get(reverse('student_dashboard'))
		# Accès direct au dashboard sans passer par courses échoue
		second_response = self.client.get(reverse('student_dashboard'))

		self.assertEqual(first_response.status_code, 200)
		self.assertEqual(second_response.status_code, 302)
		self.assertIn(reverse('login'), second_response.url)

	def test_dashboard_access_works_again_after_navigating_courses(self):
		self.client.post(reverse('login'), {
			'username': 'student1',
			'password': 'pass12345',
			'role': 'ETUDIANT',
		})

		# Visite courses (régénère le flag)
		self.client.get(reverse('course_list'))
		# Accès au dashboard fonctionne
		response1 = self.client.get(reverse('student_dashboard'))
		
		# Visite courses à nouveau (régénère le flag)
		self.client.get(reverse('course_list'))
		# Accès au dashboard fonctionne à nouveau
		response2 = self.client.get(reverse('student_dashboard'))

		self.assertEqual(response1.status_code, 200)
		self.assertEqual(response2.status_code, 200)

	def test_login_rejects_wrong_role(self):
		response = self.client.post(reverse('login'), {
			'username': 'student1',
			'password': 'pass12345',
			'role': 'ENSEIGNANT',
		})

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'Le rôle choisi ne correspond pas à votre compte.')

	def test_admin_login_requires_admin_account(self):
		response = self.client.post(reverse('admin_login'), {
			'username': 'student1',
			'password': 'pass12345',
		})

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'Cet accès est réservé aux administrateurs.')

	def test_admin_login_works_for_admin_account(self):
		response = self.client.post(reverse('admin_login'), {
			'username': 'admin1',
			'password': 'pass12345',
		})

		self.assertEqual(response.status_code, 302)
		self.assertIn(reverse('admin_dashboard'), response.url)
