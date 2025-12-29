"""
Pytest configuration and shared test fixtures.

This module provides common fixtures and configuration for all test modules.
Fixtures defined here are automatically available to all test files without
explicit imports.

Fixtures Provided:
    - mock_db_manager: Mock DatabaseManager with predefined responses
    - sample_ddl: Sample DDL statements for parser testing
    - sample_table_data: Pre-constructed Table object for testing
    - mock_gemini_response: Mock Gemini API response for generator testing

Configuration:
    - Adds src directory to Python path for module imports
    - Provides reusable test data and mocks
    - Reduces test code duplication

Usage:
    Fixtures are used by simply including them as function parameters:
    
    ```python
    def test_something(mock_db_manager):
        # mock_db_manager is automatically provided
        tables = mock_db_manager.get_all_tables()
        assert tables == ["TEST_TABLE"]
    ```
"""

import os
import sys
import pytest
from unittest.mock import Mock, MagicMock

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))


@pytest.fixture
def mock_db_manager():
    """
    Provide a mock DatabaseManager for testing.
    
    Returns a configured Mock object with predefined behavior for common
    database operations. Useful for testing components that depend on
    DatabaseManager without requiring an actual database.
    
    Returns:
        Mock object with:
            - get_all_tables(): Returns ["TEST_TABLE"]
            - get_table_schema(): Returns sample schema dict
            - execute_query(): Returns None
    
    Example:
        >>> def test_query_execution(mock_db_manager):
        ...     result = mock_db_manager.execute_query("SELECT * FROM test")
        ...     assert result is None
    """
    mock = Mock()
    mock.get_all_tables.return_value = ["TEST_TABLE"]
    mock.get_table_schema.return_value = {
        "columns": ["id", "name", "email"],
        "column_types": {"id": "integer", "name": "varchar", "email": "varchar"}
    }
    mock.execute_query.return_value = None
    return mock


@pytest.fixture
def sample_ddl():
    """
    Provide sample DDL statements for parser testing.
    
    Returns a multi-table DDL schema with various features including:
        - Primary keys
        - Foreign keys
        - NOT NULL constraints
        - DEFAULT values
        - Various data types (INTEGER, VARCHAR, DECIMAL, TIMESTAMP)
    
    Returns:
        String containing DDL for 'users' and 'orders' tables
    
    Tables:
        - users: id (PK), name (NOT NULL), email, created_at
        - orders: id (PK), user_id (FK to users), total
    
    Example:
        >>> def test_parser(sample_ddl):
        ...     parser = DDLSchemaParser()
        ...     tables = parser.parse_ddl(sample_ddl)
        ...     assert len(tables) == 2
    """
    return """
    CREATE TABLE users (
        id INTEGER PRIMARY KEY,
        name VARCHAR(100) NOT NULL,
        email VARCHAR(255),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    CREATE TABLE orders (
        id INTEGER PRIMARY KEY,
        user_id INTEGER,
        total DECIMAL(10,2),
        FOREIGN KEY (user_id) REFERENCES users(id)
    );
    """


@pytest.fixture
def sample_table_data():
    """
    Provide a pre-constructed Table object for testing.
    
    Returns a Table instance representing a simple users table with
    three columns. Useful for testing data generation and validation
    without parsing DDL.
    
    Returns:
        Table object with:
            - name: "USERS"
            - columns: ID (PK), NAME (VARCHAR(100)), EMAIL (VARCHAR(255))
            - primary_keys: ["ID"]
            - foreign_keys: [] (empty)
    
    Example:
        >>> def test_data_generation(sample_table_data):
        ...     generator = SyntheticDataGenerator()
        ...     data = generator._generate_table_data(sample_table_data, "", 0.7, 10)
        ...     assert len(data) == 10
    """
    from parsers.ddl_parser import Table, Column, DataType
    
    return Table(
        name="USERS",
        columns=[
            Column(name="ID", data_type=DataType.INTEGER, is_primary_key=True, nullable=False),
            Column(name="NAME", data_type=DataType.VARCHAR, length=100, nullable=False),
            Column(name="EMAIL", data_type=DataType.VARCHAR, length=255, nullable=True),
        ],
        primary_keys=["ID"],
        foreign_keys=[]
    )


@pytest.fixture
def mock_gemini_response():
    """
    Provide a mock Gemini API response for testing.
    
    Returns a Mock object simulating a successful Gemini API response
    with JSON data. Useful for testing data generation without making
    actual API calls.
    
    Returns:
        Mock object with:
            - text: JSON array string with one sample record
    
    Example:
        >>> @patch('google.generativeai.GenerativeModel.generate_content')
        ... def test_generation(mock_generate, mock_gemini_response):
        ...     mock_generate.return_value = mock_gemini_response
        ...     # Test data generation
    """
    mock = Mock()
    mock.text = '[{"id": 1, "name": "John Doe", "email": "john@example.com"}]'
    return mock

