"""
Test suite for health check and monitoring module.

This module tests the application's health check endpoints and readiness
probes, which are essential for container orchestration and monitoring.

Test Coverage:
    - Basic health/liveness checks
    - Database connectivity validation
    - API key configuration checks
    - Langfuse integration status
    - Uptime calculation
    - Readiness probe logic
    - Singleton pattern implementation

Health Check Types:
    1. Liveness: Is the application running?
    2. Readiness: Are all dependencies available?
    3. Component Checks: Individual service status

Test Strategy:
    Uses mocking to simulate various system states (healthy database,
    missing API keys, etc.) without requiring actual dependencies.

Running Tests:
    $ pytest tests/test_health.py -v
    $ pytest tests/test_health.py::TestHealthCheck::test_ready_success -v

Integration:
    These tests validate the health check responses used by:
        - Kubernetes liveness/readiness probes
        - Docker healthcheck
        - Monitoring systems (Prometheus, Datadog, etc.)
"""

import pytest
import os
from unittest.mock import Mock, patch
from core.health import HealthCheck, get_health_check


class TestHealthCheck:
    """
    Test suite for HealthCheck class.
    
    Validates all health check functionality including basic health,
    component-specific checks, and readiness determination.
    """
    
    def test_health_basic(self):
        """
        Test basic health/liveness endpoint.
        
        Validates that the health endpoint returns a successful response
        when the application is running, regardless of dependency status.
        
        Assertions:
            - Status is "healthy"
            - Response includes timestamp
            - Service name is correct
        """
        health_check = HealthCheck()
        result = health_check.health()
        
        assert result["status"] == "healthy"
        assert "timestamp" in result
        assert result["service"] == "synthetic-data-generation"
        
    def test_check_database_success(self, mock_db_manager):
        """Test successful database health check"""
        health_check = HealthCheck(mock_db_manager)
        result = health_check.check_database()
        
        assert result["status"] == "healthy"
        
    def test_check_database_failure(self):
        """Test failed database health check"""
        mock_db = Mock()
        mock_db.engine.connect.side_effect = Exception("Connection failed")
        
        health_check = HealthCheck(mock_db)
        result = health_check.check_database()
        
        assert result["status"] == "unhealthy"
        assert "failed" in result["message"].lower()
        
    def test_check_database_not_initialized(self):
        """Test database check when db_manager not initialized"""
        health_check = HealthCheck(None)
        result = health_check.check_database()
        
        assert result["status"] == "unknown"
        
    @patch.dict(os.environ, {"GOOGLE_API_KEY": "test_key"})
    def test_check_api_key_configured(self):
        """Test API key check when configured"""
        health_check = HealthCheck()
        result = health_check.check_api_key()
        
        assert result["status"] == "healthy"
        
    @patch.dict(os.environ, {}, clear=True)
    def test_check_api_key_missing(self):
        """Test API key check when missing"""
        health_check = HealthCheck()
        result = health_check.check_api_key()
        
        assert result["status"] == "unhealthy"
        
    @patch.dict(os.environ, {
        "LANGFUSE_PUBLIC_KEY": "test_public",
        "LANGFUSE_SECRET_KEY": "test_secret"
    })
    def test_check_langfuse_configured(self):
        """Test Langfuse check when configured"""
        health_check = HealthCheck()
        result = health_check.check_langfuse()
        
        assert result["status"] == "healthy"
        
    @patch.dict(os.environ, {}, clear=True)
    def test_check_langfuse_not_configured(self):
        """Test Langfuse check when not configured"""
        health_check = HealthCheck()
        result = health_check.check_langfuse()
        
        assert result["status"] == "warning"
        assert "optional" in result["message"].lower()
        
    def test_get_uptime(self):
        """Test uptime calculation"""
        health_check = HealthCheck()
        result = health_check.get_uptime()
        
        assert result["status"] == "healthy"
        assert "uptime_seconds" in result
        assert "uptime_human" in result
        assert result["uptime_seconds"] >= 0
        
    @patch.dict(os.environ, {"GOOGLE_API_KEY": "test_key"})
    def test_ready_success(self, mock_db_manager):
        """Test readiness check when all systems ready"""
        health_check = HealthCheck(mock_db_manager)
        result = health_check.ready()
        
        assert result["status"] == "ready"
        assert "checks" in result
        assert "database" in result["checks"]
        assert "api_key" in result["checks"]
        
    @patch.dict(os.environ, {}, clear=True)
    def test_ready_failure(self, mock_db_manager):
        """Test readiness check when critical service not ready"""
        health_check = HealthCheck(mock_db_manager)
        result = health_check.ready()
        
        assert result["status"] == "not_ready"
        
    def test_get_health_check_singleton(self):
        """Test that get_health_check returns singleton"""
        health1 = get_health_check()
        health2 = get_health_check()
        
        assert health1 is health2

