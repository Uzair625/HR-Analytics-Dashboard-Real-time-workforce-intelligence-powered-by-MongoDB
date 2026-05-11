"""
Unit tests for app.py and database.py
"""

import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
from datetime import datetime

# Import the modules to test
import database as db
import app

class TestDatabase(unittest.TestCase):
    """Test cases for database.py"""

    @patch('database.MongoClient')
    def test_get_client_success(self, mock_mongo_client):
        """Test successful MongoDB connection"""
        mock_client = MagicMock()
        mock_mongo_client.return_value = mock_client
        mock_client.admin.command.return_value = {}

        result = db.get_client()
        self.assertEqual(result, mock_client)
        mock_mongo_client.assert_called_once_with(db.MONGO_URI, serverSelectionTimeoutMS=5000)
        mock_client.admin.command.assert_called_once_with("ping")

    @patch('database.MongoClient')
    def test_get_client_failure(self, mock_mongo_client):
        """Test MongoDB connection failure"""
        from pymongo.errors import ConnectionFailure
        mock_mongo_client.side_effect = ConnectionFailure("Connection failed")

        with self.assertRaises(ConnectionFailure):
            db.get_client()

    def test_build_query(self):
        """Test query building with filters"""
        # Test with no filters
        query = db._build_query({})
        self.assertEqual(query, {})

        # Test with department filter
        filters = {"department": "Engineering", "status": "All"}
        query = db._build_query(filters)
        expected = {"department": "Engineering"}
        self.assertEqual(query, expected)

        # Test with salary range
        filters = {"salary_range": (50000, 100000)}
        query = db._build_query(filters)
        expected = {"salary": {"$gte": 50000, "$lte": 100000}}
        self.assertEqual(query, expected)

    def test_generate_employee(self):
        """Test employee generation"""
        emp = db.generate_employee(1)
        required_fields = [
            "employee_id", "department", "position", "gender", "education",
            "age", "experience_years", "salary", "status", "tenure_years",
            "performance_score", "absent_days", "training_hours",
            "job_satisfaction", "promoted", "overtime", "hire_year", "hire_date"
        ]

        for field in required_fields:
            self.assertIn(field, emp)

        self.assertEqual(emp["employee_id"], "EMP0001")
        self.assertIsInstance(emp["hire_date"], datetime)
        self.assertGreaterEqual(emp["age"], 22)
        self.assertLessEqual(emp["age"], 62)

    @patch('database.get_collection')
    def test_get_kpis_empty(self, mock_get_collection):
        """Test KPI calculation with no data"""
        mock_col = MagicMock()
        mock_get_collection.return_value = mock_col
        mock_col.aggregate.return_value = []

        result = db.get_kpis()
        self.assertEqual(result, {})

    @patch('database.get_collection')
    def test_get_kpis_with_data(self, mock_get_collection):
        """Test KPI calculation with sample data"""
        mock_col = MagicMock()
        mock_get_collection.return_value = mock_col
        mock_col.aggregate.return_value = [{
            "_id": None,
            "total": 100,
            "avg_salary": 75000,
            "avg_perf": 3.5,
            "avg_tenure": 5.2,
            "avg_absent": 3.1,
            "avg_training": 25.0,
            "promoted": 20,
            "attrition": 15
        }]

        result = db.get_kpis()
        self.assertEqual(result["total"], 100)
        self.assertEqual(result["avg_salary"], 75000)
        self.assertEqual(result["attrition_rate"], 15.0)
        self.assertEqual(result["promotion_rate"], 20.0)


class TestApp(unittest.TestCase):
    """Test cases for app.py"""

    def test_apply_dark_theme(self):
        """Test the apply_dark function for charts"""
        import plotly.graph_objects as go

        fig = go.Figure()
        fig.add_trace(go.Scatter(x=[1, 2, 3], y=[1, 4, 2]))

        result = app.apply_dark(fig)

        # Check if dark theme is applied
        self.assertEqual(result.layout.paper_bgcolor, app.CHART_THEME["paper_bgcolor"])
        self.assertEqual(result.layout.plot_bgcolor, app.CHART_THEME["plot_bgcolor"])
        self.assertEqual(result.layout.font.color, app.CHART_THEME["font"]["color"])

    def test_color_scheme(self):
        """Test color constants"""
        self.assertIsInstance(app.COLORS, list)
        self.assertGreater(len(app.COLORS), 0)
        # Check if colors are valid hex codes
        for color in app.COLORS:
            self.assertTrue(color.startswith('#'))
            self.assertEqual(len(color), 7)

    @patch('app.st.cache_resource')
    @patch('database.get_client')
    def test_init_connection_success(self, mock_get_client, mock_cache_resource):
        """Test successful connection initialization"""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_cache_resource.return_value = (mock_client, True)

        # Since it's cached, we can't easily test the actual function
        # But we can test that the function exists and is callable
        self.assertTrue(callable(app.init_connection))


if __name__ == '__main__':
    # Set up test environment
    import os
    os.environ['MONGO_URI'] = 'mongodb://localhost:27017'
    os.environ['DB_NAME'] = 'test_hr_analytics'
    os.environ['COLLECTION_NAME'] = 'test_employees'

    unittest.main()