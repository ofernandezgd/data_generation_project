"""
Health check and monitoring module for application readiness and liveness probes.

This module provides comprehensive health checking functionality for monitoring
the application's critical dependencies and overall system health. It's designed
to work with container orchestration systems (Kubernetes, Docker Compose) and
monitoring tools (Prometheus, Datadog, etc.).

Health Checks Include:
    - Database connectivity and query execution
    - API key configuration validation
    - Langfuse monitoring integration status
    - Application uptime tracking

The module provides two types of checks:
    1. Liveness (health): Basic check that app is running
    2. Readiness (ready): Comprehensive check of all dependencies

Example:
    ```python
    from database.database import DatabaseManager
    from core.health import get_health_check
    
    db_manager = DatabaseManager()
    health_check = get_health_check(db_manager)
    
    # Check if app is running
    status = health_check.health()
    
    # Check if app is ready to serve traffic
    readiness = health_check.ready()
    ```

Environment Variables:
    - GOOGLE_API_KEY: Required for AI features
    - LANGFUSE_PUBLIC_KEY: Optional for monitoring
    - LANGFUSE_SECRET_KEY: Optional for monitoring
"""

import os
import logging
from typing import Dict, Any
from datetime import datetime
from sqlalchemy import text

logger = logging.getLogger(__name__)


class HealthCheck:
    """
    Health check service for application monitoring and orchestration.
    
    Provides two levels of health checks:
        1. Basic liveness check - verifies the application is running
        2. Readiness check - verifies all critical dependencies are healthy
    
    Attributes:
        db_manager: Optional DatabaseManager instance for database health checks
        start_time: Timestamp when the health check service was initialized
    
    The readiness check validates:
        - Database connectivity (critical)
        - API key configuration (critical)
        - Langfuse monitoring (optional/warning only)
        - Application uptime
    """

    def __init__(self, db_manager=None):
        """
        Initialize the health check service.
        
        Args:
            db_manager: Optional DatabaseManager instance for database health checks.
                       If None, database checks will return 'unknown' status.
        """
        self.db_manager = db_manager
        self.start_time = datetime.now()

    def check_database(self) -> Dict[str, Any]:
        """
        Check database connectivity and query execution.
        
        Executes a simple test query (SELECT 1) to verify:
            - Database connection is established
            - Query execution works
            - Database server is responding
        
        Returns:
            Dictionary with health check results:
                - status: 'healthy', 'unhealthy', or 'unknown'
                - message: Human-readable status description
        
        Status Meanings:
            - healthy: Database is connected and responding
            - unhealthy: Database connection failed or query failed
            - unknown: Database manager not initialized
        """
        try:
            if not self.db_manager:
                return {
                    "status": "unknown",
                    "message": "Database manager not initialized",
                }

            with self.db_manager.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
                return {
                    "status": "healthy",
                    "message": "Database connection successful",
                }
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return {
                "status": "unhealthy",
                "message": f"Database connection failed: {str(e)}",
            }

    def check_api_key(self) -> Dict[str, Any]:
        """
        Check if required API keys are properly configured.
        
        Validates that the GOOGLE_API_KEY environment variable is set.
        This is critical for AI-powered features including:
            - Synthetic data generation
            - Natural language to SQL conversion
            - Query explanations
        
        Returns:
            Dictionary with health check results:
                - status: 'healthy' or 'unhealthy'
                - message: Configuration status description
        
        Security Note:
            The actual API key value is never exposed in the response,
            only its presence/absence is reported.
        """
        try:
            api_key = os.getenv("GOOGLE_API_KEY")
            if not api_key:
                return {
                    "status": "unhealthy",
                    "message": "GOOGLE_API_KEY not configured",
                }

            # Don't expose the actual key, just confirm it exists
            return {
                "status": "healthy",
                "message": "API key configured",
            }
        except Exception as e:
            logger.error(f"API key check failed: {e}")
            return {
                "status": "unhealthy",
                "message": f"API key check failed: {str(e)}",
            }

    def check_langfuse(self) -> Dict[str, Any]:
        """Check Langfuse configuration (optional)"""
        try:
            public_key = os.getenv("LANGFUSE_PUBLIC_KEY")
            secret_key = os.getenv("LANGFUSE_SECRET_KEY")

            if not public_key or not secret_key:
                return {
                    "status": "warning",
                    "message": "Langfuse not configured (optional)",
                }

            return {
                "status": "healthy",
                "message": "Langfuse configured",
            }
        except Exception as e:
            logger.error(f"Langfuse check failed: {e}")
            return {
                "status": "warning",
                "message": f"Langfuse check failed: {str(e)}",
            }

    def get_uptime(self) -> Dict[str, Any]:
        """Get application uptime"""
        try:
            uptime = datetime.now() - self.start_time
            return {
                "status": "healthy",
                "uptime_seconds": int(uptime.total_seconds()),
                "uptime_human": str(uptime).split(".")[0],
            }
        except Exception as e:
            logger.error(f"Uptime check failed: {e}")
            return {
                "status": "unknown",
                "message": f"Uptime check failed: {str(e)}",
            }

    def health(self) -> Dict[str, Any]:
        """
        Basic health/liveness check endpoint.
        
        This is a lightweight check that simply confirms the application
        process is running and responding. It doesn't validate dependencies.
        
        Use Case:
            Suitable for container liveness probes in Kubernetes/Docker
            to determine if the application needs to be restarted.
        
        Returns:
            Dictionary with:
                - status: Always 'healthy' if the application is running
                - timestamp: Current ISO timestamp
                - service: Service name identifier
        
        HTTP Equivalent:
            This check should map to a 200 OK response
        """
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "service": "synthetic-data-generation",
        }

    def ready(self) -> Dict[str, Any]:
        """
        Comprehensive readiness check for all critical dependencies.
        
        Validates that all critical services and configurations are available
        and functioning before allowing the application to serve traffic.
        
        Critical Checks (must be healthy for ready status):
            - Database: Connection and query execution
            - API Key: Google Gemini API key configured
        
        Optional Checks (warnings don't affect readiness):
            - Langfuse: Monitoring integration (optional feature)
        
        Use Case:
            Suitable for container readiness probes in Kubernetes/Docker
            to determine if the application can receive traffic.
        
        Returns:
            Dictionary with:
                - status: 'ready' or 'not_ready'
                - timestamp: Current ISO timestamp
                - service: Service name identifier
                - checks: Detailed results for each health check
        
        HTTP Equivalent:
            - ready: Should map to 200 OK
            - not_ready: Should map to 503 Service Unavailable
        """
        checks = {
            "database": self.check_database(),
            "api_key": self.check_api_key(),
            "langfuse": self.check_langfuse(),
            "uptime": self.get_uptime(),
        }

        # Determine overall status
        critical_checks = ["database", "api_key"]
        is_ready = all(
            checks[check]["status"] == "healthy" for check in critical_checks
        )

        overall_status = "ready" if is_ready else "not_ready"

        return {
            "status": overall_status,
            "timestamp": datetime.now().isoformat(),
            "service": "synthetic-data-generation",
            "checks": checks,
        }


# Singleton instance
_health_check_instance = None


def get_health_check(db_manager=None) -> HealthCheck:
    """
    Get or create the singleton health check instance.
    
    Uses a singleton pattern to ensure only one health check instance
    exists throughout the application lifecycle, maintaining consistent
    uptime tracking and state.
    
    Args:
        db_manager: Optional DatabaseManager instance. Only used when
                   creating the instance for the first time. Subsequent
                   calls ignore this parameter.
    
    Returns:
        The singleton HealthCheck instance
    
    Example:
        >>> health = get_health_check(db_manager)
        >>> status = health.ready()
        >>> print(status['status'])
        'ready'
    """
    global _health_check_instance
    if _health_check_instance is None:
        _health_check_instance = HealthCheck(db_manager)
    return _health_check_instance

