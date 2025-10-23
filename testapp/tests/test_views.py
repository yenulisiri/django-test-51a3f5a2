from django.test import TestCase
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from django.urls import reverse
from django.contrib.auth.models import User
from testapp.models import Calculation
import time

class ViewTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client.force_authenticate(user=self.user)

    def test_get_endpoint(self):
        Calculation.objects.create(operand1=10.0, operator='+', operand2=5.0, result=15.0)
        url = reverse('calculation-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['result'], 15.0)

    def test_get_endpoint_detail(self):
        calculation = Calculation.objects.create(operand1=10.0, operator='+', operand2=5.0, result=15.0)
        url = reverse('calculation-detail', args=[calculation.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['result'], 15.0)

    def test_get_endpoint_detail_not_found(self):
        url = reverse('calculation-detail', args=[999])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
            
    def test_post_endpoint(self):
        url = reverse('calculation-list')
        data = {
            'operand1': 10.0,
            'operator': '+',
            'operand2': 5.0
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Calculation.objects.count(), 1)
        self.assertEqual(Calculation.objects.get().result, 15.0)

    def test_post_endpoint_division_by_zero(self):
        url = reverse('calculation-list')
        data = {
            'operand1': 10.0,
            'operator': '/',
            'operand2': 0.0
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('non_field_errors', response.data)

    def test_post_endpoint_invalid_operator(self):
        url = reverse('calculation-list')
        data = {
            'operand1': 10.0,
            'operator': '%',
            'operand2': 5.0
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        calculation = Calculation.objects.get()
        self.assertIsNone(calculation.result)
        self.assertIsNotNone(calculation.error)
        self.assertIn("Invalid operator", calculation.error)

    def test_put_endpoint(self):
        calculation = Calculation.objects.create(operand1=10.0, operator='+', operand2=5.0, result=15.0)
        url = reverse('calculation-detail', args=[calculation.id])
        data = {
            'operand1': 20.0,
            'operator': '*',
            'operand2': 2.0
        }
        response = self.client.put(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        calculation.refresh_from_db()
        self.assertEqual(calculation.result, 40.0)

    def test_put_endpoint_not_found(self):
        url = reverse('calculation-detail', args=[999])
        data = {
            'operand1': 20.0,
            'operator': '*',
            'operand2': 2.0
        }
        response = self.client.put(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_delete_endpoint(self):
        calculation = Calculation.objects.create(operand1=10.0, operator='+', operand2=5.0, result=15.0)
        url = reverse('calculation-detail', args=[calculation.id])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Calculation.objects.count(), 0)

    def test_delete_endpoint_not_found(self):
        url = reverse('calculation-detail', args=[999])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_process_valid_integer_input(self):
        url = reverse('calculation-list')
        data = {'operand1': '123', 'operator': '+', 'operand2': '0'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        calculation = Calculation.objects.last()
        self.assertEqual(calculation.operand1, 123.0)

    def test_process_valid_decimal_input(self):
        url = reverse('calculation-list')
        data = {'operand1': '3.14', 'operator': '+', 'operand2': '0'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        calculation = Calculation.objects.last()
        self.assertEqual(calculation.operand1, 3.14)

    def test_reject_non_numeric_input(self):
        url = reverse('calculation-list')
        data = {'operand1': 'abc', 'operator': '+', 'operand2': '0'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('operand1', response.data)

    def test_decimal_addition(self):
        url = reverse('calculation-list')
        data = {'operand1': 12.34, 'operator': '+', 'operand2': 56.78}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['result'], 69.12)
        calculation = Calculation.objects.last()
        self.assertEqual(calculation.operand1, 12.34)
        self.assertEqual(calculation.operand2, 56.78)
        self.assertEqual(calculation.result, 69.12)

    def test_decimal_multiplication(self):
        url = reverse('calculation-list')
        data = {'operand1': 3.14, 'operator': '*', 'operand2': 2.5}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['result'], 7.85)
        calculation = Calculation.objects.last()
        self.assertEqual(calculation.operand1, 3.14)
        self.assertEqual(calculation.operand2, 2.5)
        self.assertEqual(calculation.result, 7.85)

    def test_large_number_addition(self):
        url = reverse('calculation-list')
        data = {'operand1': 999999999999999999, 'operator': '+', 'operand2': 1}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['result'], 1000000000000000000.0)

    def test_large_decimal_subtraction(self):
        url = reverse('calculation-list')
        data = {'operand1': 999999999999999999.99, 'operator': '-', 'operand2': 0.01}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['result'], 999999999999999999.98)

    def test_rejection_division_by_zero(self):
       url = reverse('calculation-list')
       data = {'operand1': 10, 'operator': '/', 'operand2': 0}
       response = self.client.post(url, data, format='json')
       self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
       self.assertIn('non_field_errors', response.data)
       self.assertIn('Division by zero is not allowed.', response.data['non_field_errors'])

    def test_calculation_response_time(self):
        url = reverse('calculation-list')
        data = {'operand1': 1000, 'operator': '+', 'operand2': 2000}

        start_time = time.time()
        response = self.client.post(url, data, format='json')
        end_time = time.time()

        response_time = end_time - start_time
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['result'], 3000.0)

        self.assertLess(response_time, 0.5)