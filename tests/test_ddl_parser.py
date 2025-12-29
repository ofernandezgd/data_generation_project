"""
Test suite for DDL parser module.

This module contains comprehensive tests for the DDL schema parser,
validating its ability to extract table structures, columns, constraints,
and relationships from SQL DDL statements.

Test Coverage:
    - Basic table parsing
    - Primary key detection
    - Foreign key relationships
    - Data type parsing with parameters
    - Constraint parsing (NOT NULL, DEFAULT)
    - Edge cases (empty DDL, invalid syntax)
    - Schema summary generation

Test Strategy:
    Uses pytest fixtures (sample_ddl) to provide consistent test data.
    Each test focuses on a specific aspect of DDL parsing to ensure
    comprehensive coverage and easy debugging.

Running Tests:
    $ pytest tests/test_ddl_parser.py -v
    $ pytest tests/test_ddl_parser.py::TestDDLSchemaParser::test_parse_simple_table
"""

import pytest
from parsers.ddl_parser import DDLSchemaParser, DataType


class TestDDLSchemaParser:
    """
    Test suite for DDLSchemaParser class.
    
    Tests the parser's ability to correctly extract and structure
    information from SQL DDL statements. Validates all aspects of
    schema parsing including tables, columns, data types, and constraints.
    """
    
    def test_parse_simple_table(self, sample_ddl):
        """
        Test basic DDL parsing functionality.
        
        Validates that the parser correctly identifies and extracts multiple
        CREATE TABLE statements, including table names and column counts.
        
        Assertions:
            - Correct number of tables parsed
            - Correct table names extracted
            - Correct number of columns per table
        """
        parser = DDLSchemaParser()
        tables = parser.parse_ddl(sample_ddl)
        
        assert len(tables) == 2
        assert tables[0].name == "USERS"
        assert len(tables[0].columns) == 4
        
    def test_parse_primary_key(self, sample_ddl):
        """Test primary key detection"""
        parser = DDLSchemaParser()
        tables = parser.parse_ddl(sample_ddl)
        
        users_table = tables[0]
        id_column = next(col for col in users_table.columns if col.name == "ID")
        
        assert id_column.is_primary_key
        assert not id_column.nullable
        
    def test_parse_foreign_key(self, sample_ddl):
        """Test foreign key detection"""
        parser = DDLSchemaParser()
        tables = parser.parse_ddl(sample_ddl)
        
        orders_table = tables[1]
        assert len(orders_table.foreign_keys) == 1
        
        fk_col, fk_table, fk_column = orders_table.foreign_keys[0]
        assert fk_col == "USER_ID"
        assert fk_table == "USERS"
        assert fk_column == "ID"
        
    def test_parse_data_types(self, sample_ddl):
        """Test data type parsing"""
        parser = DDLSchemaParser()
        tables = parser.parse_ddl(sample_ddl)
        
        users_table = tables[0]
        
        id_col = next(col for col in users_table.columns if col.name == "ID")
        assert id_col.data_type == DataType.INTEGER
        
        name_col = next(col for col in users_table.columns if col.name == "NAME")
        assert name_col.data_type == DataType.VARCHAR
        assert name_col.length == 100
        
    def test_parse_not_null_constraint(self, sample_ddl):
        """Test NOT NULL constraint parsing"""
        parser = DDLSchemaParser()
        tables = parser.parse_ddl(sample_ddl)
        
        users_table = tables[0]
        name_col = next(col for col in users_table.columns if col.name == "NAME")
        email_col = next(col for col in users_table.columns if col.name == "EMAIL")
        
        assert not name_col.nullable
        assert email_col.nullable
        
    def test_empty_ddl(self):
        """Test parsing empty DDL"""
        parser = DDLSchemaParser()
        tables = parser.parse_ddl("")
        
        assert len(tables) == 0
        
    def test_invalid_ddl(self):
        """Test parsing invalid DDL"""
        parser = DDLSchemaParser()
        invalid_ddl = "THIS IS NOT VALID SQL"
        tables = parser.parse_ddl(invalid_ddl)
        
        assert len(tables) == 0
        
    def test_get_schema_summary(self, sample_ddl):
        """Test schema summary generation"""
        parser = DDLSchemaParser()
        tables = parser.parse_ddl(sample_ddl)
        summary = parser.get_schema_summary(tables)
        
        assert summary["total_tables"] == 2
        assert len(summary["tables"]) == 2
        assert summary["tables"][0]["name"] == "USERS"

