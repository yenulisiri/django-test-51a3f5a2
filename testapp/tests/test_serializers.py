from django.test import TestCase
from rest_framework.test import APITestCase
from django.contrib.auth.models import User
from testapp.models import Calculation
from testapp.serializers import CalculationSerializer

class SerializerTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.calculation_data = {
            'operand1': 10.0,
            'operator': '+',
            'operand2': 5.0
        }
            
    def test_serializer_valid_data(self):
        serializer = CalculationSerializer(data=self.calculation_data)
        self.assertTrue(serializer.is_valid())

    def test_serializer_create(self):
        serializer = CalculationSerializer(data=self.calculation_data)
        serializer.is_valid(raise_exception=True)
        calculation = serializer.save()
        self.assertEqual(calculation.result, 15.0)
            
    def test_serializer_invalid_data(self):
        invalid_data = {
            'operand1': 10.0,
            'operator': '/',
            'operand2': 0.0
        }
        serializer = CalculationSerializer(data=invalid_data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('non_field_errors', serializer.errors)
        self.assertEqual(serializer.errors['non_field_errors'][0], 'Division by zero is not allowed.')

    def test_serializer_invalid_operator(self):
            invalid_data = {
                'operand1': 10.0,
                'operator': '%',
                'operand2': 5.0
            }
            serializer = CalculationSerializer(data=invalid_data)
            serializer.is_valid()
            calculation = serializer.create(serializer.validated_data)
            self.assertIsNone(calculation.result)
            self.assertIsNotNone(calculation.error)
            self.assertIn("Invalid operator", calculation.error)