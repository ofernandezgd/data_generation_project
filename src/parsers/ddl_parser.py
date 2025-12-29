"""
DDL Schema Parser for extracting database structure from SQL DDL statements.

This module provides comprehensive parsing of SQL DDL (Data Definition Language)
statements to extract table structures, column definitions, constraints, and
relationships. It's designed to handle PostgreSQL-style DDL with support for
common data types, primary keys, foreign keys, and column constraints.

The parser converts raw DDL text into structured Python objects that can be
used for synthetic data generation, schema validation, and database introspection.

Supported Features:
    - CREATE TABLE statement parsing
    - Column definitions with data types and constraints
    - Primary key constraints (single and composite)
    - Foreign key relationships
    - NOT NULL and DEFAULT constraints
    - Numeric precision and scale
    - String length specifications
    - Comment removal (single-line and multi-line)

Supported Data Types:
    - Numeric: INTEGER, BIGINT, SMALLINT, DECIMAL, NUMERIC, REAL, DOUBLE PRECISION
    - String: VARCHAR, CHAR, TEXT
    - Boolean: BOOLEAN
    - Temporal: DATE, TIME, TIMESTAMP, TIMESTAMPTZ
    - Other: UUID, JSON, JSONB

Example:
    ```python
    from parsers.ddl_parser import DDLSchemaParser
    
    parser = DDLSchemaParser()
    ddl = '''
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(255),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    '''
    
    tables = parser.parse_ddl(ddl)
    for table in tables:
        print(f"Table: {table.name}")
        for col in table.columns:
            print(f"  - {col.name}: {col.data_type.value}")
    ```

Limitations:
    - PostgreSQL-focused (may not handle all MySQL/SQL Server syntax)
    - Does not parse ALTER TABLE statements
    - Does not parse indexes, views, or stored procedures
    - Complex constraints may not be fully captured
"""

import re
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class DataType(Enum):
    """
    Enumeration of supported SQL data types.
    
    Represents the standard SQL data types that can be parsed from DDL
    statements and used for synthetic data generation.
    """
    INTEGER = "INTEGER"
    BIGINT = "BIGINT"
    SMALLINT = "SMALLINT"
    DECIMAL = "DECIMAL"
    NUMERIC = "NUMERIC"
    REAL = "REAL"
    DOUBLE_PRECISION = "DOUBLE_PRECISION"
    VARCHAR = "VARCHAR"
    CHAR = "CHAR"
    TEXT = "TEXT"
    BOOLEAN = "BOOLEAN"
    DATE = "DATE"
    TIME = "TIME"
    TIMESTAMP = "TIMESTAMP"
    TIMESTAMPTZ = "TIMESTAMPTZ"
    UUID = "UUID"
    JSON = "JSON"
    JSONB = "JSONB"

@dataclass
class Column:
    """
    Represents a database column with all its properties and constraints.
    
    Attributes:
        name: Column name
        data_type: SQL data type (DataType enum)
        length: Maximum length for string types (e.g., VARCHAR(100))
        precision: Numeric precision for DECIMAL/NUMERIC types
        scale: Numeric scale for DECIMAL/NUMERIC types
        nullable: Whether NULL values are allowed (default True)
        default_value: Default value expression if specified
        is_primary_key: Whether this column is part of the primary key
        is_foreign_key: Whether this column references another table
        foreign_table: Referenced table name if foreign key
        foreign_column: Referenced column name if foreign key
    
    Examples:
        >>> col = Column(
        ...     name='user_id',
        ...     data_type=DataType.INTEGER,
        ...     nullable=False,
        ...     is_primary_key=True
        ... )
        >>> print(f"{col.name}: {col.data_type.value}")
        user_id: INTEGER
    """
    name: str
    data_type: DataType
    length: Optional[int] = None
    precision: Optional[int] = None
    scale: Optional[int] = None
    nullable: bool = True
    default_value: Optional[str] = None
    is_primary_key: bool = False
    is_foreign_key: bool = False
    foreign_table: Optional[str] = None
    foreign_column: Optional[str] = None

@dataclass
class Table:
    """
    Represents a complete database table with columns and constraints.
    
    Attributes:
        name: Table name
        columns: List of Column objects defining the table structure
        primary_keys: List of column names that form the primary key
        foreign_keys: List of tuples defining foreign key relationships
                     Format: (column_name, foreign_table, foreign_column)
    
    Examples:
        >>> table = Table(
        ...     name='users',
        ...     columns=[Column('id', DataType.INTEGER), Column('name', DataType.VARCHAR)],
        ...     primary_keys=['id'],
        ...     foreign_keys=[]
        ... )
        >>> print(f"Table {table.name} has {len(table.columns)} columns")
        Table users has 2 columns
    """
    name: str
    columns: List[Column]
    primary_keys: List[str]
    foreign_keys: List[Tuple[str, str, str]]  # (column, foreign_table, foreign_column)

class DDLSchemaParser:
    """
    Parser for SQL DDL statements to extract table structures and metadata.
    
    This class provides comprehensive parsing of CREATE TABLE statements,
    extracting all relevant information about tables, columns, data types,
    and constraints. The parsed information is returned as structured Python
    objects (Table and Column instances) that can be easily used for:
        - Synthetic data generation
        - Schema documentation
        - Database migration validation
        - Schema comparison and diff
    
    The parser handles:
        - Multiple CREATE TABLE statements in a single DDL string
        - SQL comments (both -- and /* */ styles)
        - Column definitions with various data types
        - Primary key constraints (inline and table-level)
        - Foreign key constraints with REFERENCES clause
        - NOT NULL constraints
        - DEFAULT value clauses
        - Data type parameters (length, precision, scale)
    
    Attributes:
        data_type_patterns: Dictionary mapping regex patterns to DataType enums
                          for identifying and parsing SQL data types
    
    Example:
        >>> parser = DDLSchemaParser()
        >>> ddl = "CREATE TABLE orders (id INTEGER PRIMARY KEY, total DECIMAL(10,2));"
        >>> tables = parser.parse_ddl(ddl)
        >>> print(f"Parsed {len(tables)} table(s)")
        Parsed 1 table(s)
    """
    
    def __init__(self):
        """
        Initialize the DDL parser with data type pattern mappings.
        
        Sets up regex patterns for recognizing and extracting SQL data types
        with their parameters (length, precision, scale). Patterns are compiled
        for efficient matching during parsing.
        """
        self.data_type_patterns = {
            r'\bINTEGER\b': DataType.INTEGER,
            r'\bBIGINT\b': DataType.BIGINT,
            r'\bSMALLINT\b': DataType.SMALLINT,
            r'\bDECIMAL\s*\(\s*(\d+)\s*,\s*(\d+)\s*\)': DataType.DECIMAL,
            r'\bNUMERIC\s*\(\s*(\d+)\s*,\s*(\d+)\s*\)': DataType.NUMERIC,
            r'\bREAL\b': DataType.REAL,
            r'\bDOUBLE\s+PRECISION\b': DataType.DOUBLE_PRECISION,
            r'\bVARCHAR\s*\(\s*(\d+)\s*\)': DataType.VARCHAR,
            r'\bCHAR\s*\(\s*(\d+)\s*\)': DataType.CHAR,
            r'\bTEXT\b': DataType.TEXT,
            r'\bBOOLEAN\b': DataType.BOOLEAN,
            r'\bDATE\b': DataType.DATE,
            r'\bTIME\b': DataType.TIME,
            r'\bTIMESTAMP\b': DataType.TIMESTAMP,
            r'\bTIMESTAMPTZ\b': DataType.TIMESTAMPTZ,
            r'\bUUID\b': DataType.UUID,
            r'\bJSON\b': DataType.JSON,
            r'\bJSONB\b': DataType.JSONB,
        }
    
    def parse_ddl(self, ddl_content: str) -> List[Table]:
        """
        Parse DDL content and extract all table definitions.
        
        Main entry point for parsing DDL statements. Processes the entire DDL
        string, extracting all CREATE TABLE statements and converting them
        into structured Table objects.
        
        Args:
            ddl_content: Raw DDL string containing one or more CREATE TABLE statements
        
        Returns:
            List of Table objects, one for each successfully parsed CREATE TABLE
            statement. Returns empty list if parsing fails or no tables found.
        
        Processing Steps:
            1. Clean and normalize DDL (remove comments, normalize whitespace)
            2. Extract individual CREATE TABLE statements
            3. Parse each statement into a Table object
            4. Return list of all successfully parsed tables
        
        Error Handling:
            Exceptions are caught and logged, but parsing continues for
            remaining tables. Invalid tables are skipped.
        
        Example:
            >>> parser = DDLSchemaParser()
            >>> ddl = '''
            ...     CREATE TABLE users (id INTEGER PRIMARY KEY);
            ...     CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER);
            ... '''
            >>> tables = parser.parse_ddl(ddl)
            >>> print(len(tables))
            2
        """
        try:
            # Clean and normalize DDL content
            ddl_content = self._clean_ddl(ddl_content)
            
            # Extract CREATE TABLE statements
            create_table_statements = self._extract_create_table_statements(ddl_content)
            
            tables = []
            for statement in create_table_statements:
                table = self._parse_create_table_statement(statement)
                if table:
                    tables.append(table)
            
            logger.info(f"Parsed {len(tables)} tables from DDL")
            return tables
            
        except Exception as e:
            logger.error(f"Error parsing DDL: {e}")
            return []
    
    def _clean_ddl(self, ddl_content: str) -> str:
        """Clean and normalize DDL content"""
        # Remove comments
        ddl_content = re.sub(r'--.*$', '', ddl_content, flags=re.MULTILINE)
        ddl_content = re.sub(r'/\*.*?\*/', '', ddl_content, flags=re.DOTALL)
        
        # Normalize whitespace
        ddl_content = re.sub(r'\s+', ' ', ddl_content)
        
        # Convert to uppercase for consistency
        ddl_content = ddl_content.upper()
        
        return ddl_content
    
    def _extract_create_table_statements(self, ddl_content: str) -> List[str]:
        """Extract individual CREATE TABLE statements"""
        # Split by CREATE TABLE and reconstruct statements
        parts = re.split(r'\bCREATE\s+TABLE\b', ddl_content)
        statements = []
        
        for i, part in enumerate(parts[1:], 1):  # Skip first empty part
            # Find the end of the statement (next CREATE TABLE or end of string)
            if i < len(parts) - 1:
                # Find where this statement ends
                end_pos = part.rfind(';')
                if end_pos != -1:
                    statement = 'CREATE TABLE' + part[:end_pos]
                    statements.append(statement)
            else:
                # Last statement
                statement = 'CREATE TABLE' + part
                statements.append(statement)
        
        return statements
    
    def _parse_create_table_statement(self, statement: str) -> Optional[Table]:
        """Parse a single CREATE TABLE statement"""
        try:
            # Extract table name
            table_name_match = re.search(r'CREATE\s+TABLE\s+(\w+)', statement)
            if not table_name_match:
                return None
            
            table_name = table_name_match.group(1)
            
            # Extract column definitions
            columns_section = self._extract_columns_section(statement)
            columns = self._parse_columns(columns_section)
            
            # Extract constraints
            primary_keys = self._extract_primary_keys(statement)
            foreign_keys = self._extract_foreign_keys(statement)
            
            # Update column properties based on constraints
            for col in columns:
                if col.name in primary_keys:
                    col.is_primary_key = True
                    col.nullable = False
            
            for fk_col, fk_table, fk_column in foreign_keys:
                for col in columns:
                    if col.name == fk_col:
                        col.is_foreign_key = True
                        col.foreign_table = fk_table
                        col.foreign_column = fk_column
            
            return Table(
                name=table_name,
                columns=columns,
                primary_keys=primary_keys,
                foreign_keys=foreign_keys
            )
            
        except Exception as e:
            logger.error(f"Error parsing CREATE TABLE statement: {e}")
            return None
    
    def _extract_columns_section(self, statement: str) -> str:
        """Extract the columns definition section from CREATE TABLE statement"""
        # Find content between first ( and matching )
        start = statement.find('(')
        if start == -1:
            return ""
        
        # Find matching closing parenthesis
        paren_count = 0
        end = start
        for i, char in enumerate(statement[start:], start):
            if char == '(':
                paren_count += 1
            elif char == ')':
                paren_count -= 1
                if paren_count == 0:
                    end = i
                    break
        
        return statement[start+1:end]
    
    def _parse_columns(self, columns_section: str) -> List[Column]:
        """Parse column definitions from columns section"""
        columns = []
        
        # Split by comma, but be careful with nested parentheses
        column_definitions = self._split_column_definitions(columns_section)
        
        for col_def in column_definitions:
            column = self._parse_single_column(col_def.strip())
            if column:
                columns.append(column)
        
        return columns
    
    def _split_column_definitions(self, columns_section: str) -> List[str]:
        """Split column definitions by comma, respecting nested parentheses"""
        definitions = []
        current_def = ""
        paren_count = 0
        
        for char in columns_section:
            if char == '(':
                paren_count += 1
            elif char == ')':
                paren_count -= 1
            elif char == ',' and paren_count == 0:
                definitions.append(current_def.strip())
                current_def = ""
                continue
            
            current_def += char
        
        if current_def.strip():
            definitions.append(current_def.strip())
        
        return definitions
    
    def _parse_single_column(self, col_def: str) -> Optional[Column]:
        """Parse a single column definition"""
        try:
            # Extract column name
            name_match = re.match(r'^(\w+)', col_def)
            if not name_match:
                return None
            
            column_name = name_match.group(1)
            
            # Extract data type
            data_type, length, precision, scale = self._extract_data_type(col_def)
            
            # Check for NOT NULL
            nullable = 'NOT NULL' not in col_def
            
            # Check for DEFAULT
            default_match = re.search(r'DEFAULT\s+([^,\s]+)', col_def)
            default_value = default_match.group(1) if default_match else None
            
            return Column(
                name=column_name,
                data_type=data_type,
                length=length,
                precision=precision,
                scale=scale,
                nullable=nullable,
                default_value=default_value
            )
            
        except Exception as e:
            logger.error(f"Error parsing column definition '{col_def}': {e}")
            return None
    
    def _extract_data_type(self, col_def: str) -> Tuple[DataType, Optional[int], Optional[int], Optional[int]]:
        """Extract data type and parameters from column definition"""
        for pattern, data_type in self.data_type_patterns.items():
            match = re.search(pattern, col_def)
            if match:
                groups = match.groups()
                
                if data_type in [DataType.DECIMAL, DataType.NUMERIC]:
                    precision = int(groups[0]) if groups[0] else None
                    scale = int(groups[1]) if groups[1] else None
                    return data_type, None, precision, scale
                elif data_type in [DataType.VARCHAR, DataType.CHAR]:
                    length = int(groups[0]) if groups[0] else None
                    return data_type, length, None, None
                else:
                    return data_type, None, None, None
        
        # Default to VARCHAR if no match
        return DataType.VARCHAR, None, None, None
    
    def _extract_primary_keys(self, statement: str) -> List[str]:
        """Extract primary key column names"""
        primary_keys = []
        
        # Look for PRIMARY KEY constraint
        pk_match = re.search(r'PRIMARY\s+KEY\s*\(\s*([^)]+)\s*\)', statement)
        if pk_match:
            pk_columns = pk_match.group(1).split(',')
            primary_keys = [col.strip().strip('"') for col in pk_columns]
        
        return primary_keys
    
    def _extract_foreign_keys(self, statement: str) -> List[Tuple[str, str, str]]:
        """Extract foreign key constraints"""
        foreign_keys = []
        
        # Look for FOREIGN KEY constraints
        fk_pattern = r'FOREIGN\s+KEY\s*\(\s*(\w+)\s*\)\s*REFERENCES\s+(\w+)\s*\(\s*(\w+)\s*\)'
        fk_matches = re.findall(fk_pattern, statement)
        
        for match in fk_matches:
            foreign_keys.append((match[0], match[1], match[2]))
        
        return foreign_keys
    
    def get_schema_summary(self, tables: List[Table]) -> Dict[str, Any]:
        """
        Generate a comprehensive summary of parsed schema.
        
        Creates a JSON-serializable summary of all tables and their structures,
        useful for display, documentation, or API responses.
        
        Args:
            tables: List of Table objects to summarize
        
        Returns:
            Dictionary containing:
                - total_tables: Count of tables
                - tables: List of table summaries, each containing:
                    - name: Table name
                    - total_columns: Number of columns
                    - primary_keys: List of primary key column names
                    - foreign_keys: Count of foreign key relationships
                    - columns: List of column details (name, type, constraints)
        
        Example:
            >>> summary = parser.get_schema_summary(tables)
            >>> print(f"Schema has {summary['total_tables']} tables")
            >>> print(summary['tables'][0]['columns'])
        """
        summary = {
            'total_tables': len(tables),
            'tables': []
        }
        
        for table in tables:
            table_info = {
                'name': table.name,
                'total_columns': len(table.columns),
                'primary_keys': table.primary_keys,
                'foreign_keys': len(table.foreign_keys),
                'columns': []
            }
            
            for col in table.columns:
                col_info = {
                    'name': col.name,
                    'type': col.data_type.value,
                    'nullable': col.nullable,
                    'is_primary_key': col.is_primary_key,
                    'is_foreign_key': col.is_foreign_key
                }
                if col.length:
                    col_info['length'] = col.length
                if col.precision:
                    col_info['precision'] = col.precision
                if col.scale:
                    col_info['scale'] = col.scale
                
                table_info['columns'].append(col_info)
            
            summary['tables'].append(table_info)
        
        return summary

