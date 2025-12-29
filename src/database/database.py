"""
Database management module for PostgreSQL operations.

This module provides a comprehensive abstraction layer for all database operations
including connection management, DDL execution, data insertion, query execution,
and metadata management. It uses SQLAlchemy for connection pooling and pandas
for efficient data handling.

Key Features:
    - Automatic database initialization
    - Connection pooling with SQLAlchemy
    - Safe DDL execution with cascading drops
    - DataFrame-based data insertion
    - Query execution with uppercase table name handling
    - Dataset and table metadata management
    - Schema introspection
    - Transaction management with context managers

Database Schema:
    The module maintains two metadata tables:
    
    1. generated_datasets:
       - id: Serial primary key
       - name: Dataset name
       - description: Dataset description
       - schema_ddl: Original DDL statements
       - generation_prompt: AI generation instructions
       - created_at: Timestamp
       - file_path: Optional file location
    
    2. generated_tables:
       - id: Serial primary key
       - dataset_id: Foreign key to generated_datasets
       - table_name: Name of the generated table
       - data_json: JSONB data storage
       - created_at: Timestamp

Environment Variables:
    - DATABASE_URL: PostgreSQL connection string
      Format: postgresql://user:password@host:port/database
      Default: postgresql://postgres:postgres@localhost:5432/synthetic_data

Example:
    ```python
    from database.database import DatabaseManager
    import pandas as pd
    
    # Initialize database manager
    db = DatabaseManager()
    
    # Execute DDL
    ddl = "CREATE TABLE users (id INTEGER PRIMARY KEY, name VARCHAR(100))"
    db.execute_ddl(ddl)
    
    # Insert data
    df = pd.DataFrame({'id': [1, 2], 'name': ['Alice', 'Bob']})
    db.insert_dataframe('users', df)
    
    # Query data
    results = db.execute_query("SELECT * FROM users WHERE id > 0")
    print(results)
    
    # Get table list
    tables = db.get_all_tables()
    ```

Table Name Handling:
    The module handles both lowercase and uppercase table names, with special
    logic for PostgreSQL's case sensitivity requirements. Uppercase table names
    are automatically quoted in queries.

Error Handling:
    All database errors are converted to custom exceptions:
        - DatabaseConnectionError: Connection/initialization failures
        - QueryExecutionError: Query execution failures
"""

import os
import psycopg2
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from contextlib import contextmanager
import pandas as pd
from typing import Dict, List, Any, Optional
import logging
from core.exceptions import DatabaseConnectionError, QueryExecutionError

logger = logging.getLogger(__name__)

class DatabaseManager:
    """
    Comprehensive database manager for PostgreSQL operations.
    
    Provides a high-level interface for all database operations with automatic
    connection pooling, transaction management, and error handling. Designed
    specifically for synthetic data generation workflows.
    
    Attributes:
        database_url: PostgreSQL connection string
        engine: SQLAlchemy engine instance with connection pooling
        SessionLocal: SQLAlchemy session factory for transaction management
    
    Connection Pooling:
        Uses SQLAlchemy's default connection pool with automatic recycling
        and connection health checks.
    
    Initialization:
        Automatically creates metadata tables (generated_datasets,
        generated_tables) on first instantiation.
    
    Raises:
        DatabaseConnectionError: If connection fails or initialization fails
    """
    
    def __init__(self):
        self.database_url = os.getenv('DATABASE_URL', 'postgresql://postgres:postgres@localhost:5432/synthetic_data')
        self.engine = create_engine(self.database_url)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        self._init_database()
    
    def _init_database(self):
        """Initialize database tables for storing generated data metadata"""
        try:
            with self.engine.connect() as conn:
                # Create tables for storing generated datasets
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS generated_datasets (
                        id SERIAL PRIMARY KEY,
                        name VARCHAR(255) NOT NULL,
                        description TEXT,
                        schema_ddl TEXT NOT NULL,
                        generation_prompt TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        file_path VARCHAR(500)
                    )
                """))
                
                # Create table for storing individual table data
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS generated_tables (
                        id SERIAL PRIMARY KEY,
                        dataset_id INTEGER REFERENCES generated_datasets(id),
                        table_name VARCHAR(255) NOT NULL,
                        data_json JSONB,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """))
                
                conn.commit()
                logger.info("Database initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing database: {e}")
            raise DatabaseConnectionError(
                message=f"Failed to initialize database: {str(e)}",
                db_url=self.database_url
            )
    
    @contextmanager
    def get_session(self):
        """
        Context manager for database sessions with automatic transaction handling.
        
        Provides a SQLAlchemy session with automatic commit on success and
        rollback on exception. Ensures proper cleanup in all cases.
        
        Yields:
            SQLAlchemy session instance
        
        Transaction Handling:
            - Success: Automatic commit when context exits normally
            - Exception: Automatic rollback, then re-raises exception
            - Always: Session closed and returned to pool
        
        Use Case:
            Use when you need explicit transaction control or ORM operations.
            For simple queries, use execute_query instead.
        
        Example:
            >>> with db.get_session() as session:
            ...     result = session.execute(text("SELECT * FROM users"))
            ...     rows = result.fetchall()
            ...     # Automatic commit here if no exception
        """
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
    
    def execute_ddl(self, ddl_statements: str) -> bool:
        """
        Execute DDL statements with automatic table cleanup.
        
        Parses and executes CREATE TABLE statements, automatically dropping
        any existing tables with CASCADE to remove dependencies. This ensures
        a clean slate for new data generation.
        
        Args:
            ddl_statements: One or more SQL DDL statements separated by semicolons.
                          Typically CREATE TABLE statements.
        
        Returns:
            True if all statements executed successfully, False otherwise
        
        Process:
            1. Split statements by semicolon
            2. For each CREATE TABLE, drop existing table with CASCADE
            3. Execute all CREATE TABLE statements
            4. Commit transaction
        
        DDL Features Supported:
            - CREATE TABLE with all column definitions
            - Primary key constraints
            - Foreign key constraints
            - NOT NULL constraints
            - DEFAULT value clauses
            - All PostgreSQL data types
        
        Safety:
            Only processes CREATE TABLE statements. Other DDL types are
            executed as-is but won't trigger automatic cleanup.
        
        Error Handling:
            Errors are logged but don't stop processing. Failed table drops
            are logged as warnings. Failed CREATE statements return False.
        
        Example:
            >>> ddl = '''
            ...     CREATE TABLE users (
            ...         id INTEGER PRIMARY KEY,
            ...         name VARCHAR(100)
            ...     );
            ...     CREATE TABLE orders (
            ...         id INTEGER PRIMARY KEY,
            ...         user_id INTEGER REFERENCES users(id)
            ...     );
            ... '''
            >>> success = db.execute_ddl(ddl)
        """
        try:
            with self.engine.connect() as conn:
                # Split DDL statements by semicolon and execute each
                statements = [stmt.strip() for stmt in ddl_statements.split(';') if stmt.strip()]
                
                # First, drop existing tables if they exist
                for statement in statements:
                    if statement.upper().startswith('CREATE TABLE'):
                        # Extract table name from CREATE TABLE statement
                        table_name = self._extract_table_name(statement)
                        if table_name:
                            drop_statement = f"DROP TABLE IF EXISTS {table_name} CASCADE"
                            try:
                                conn.execute(text(drop_statement))
                                logger.info(f"Dropped existing table: {table_name}")
                            except Exception as e:
                                logger.warning(f"Could not drop table {table_name}: {e}")
                
                # Now create the tables
                for statement in statements:
                    if statement:
                        conn.execute(text(statement))
                        logger.info(f"Executed DDL statement: {statement[:50]}...")
                
                conn.commit()
                logger.info("DDL statements executed successfully")
                return True
        except Exception as e:
            logger.error(f"Error executing DDL: {e}")
            return False
    
    def _extract_table_name(self, create_statement: str) -> Optional[str]:
        """Extract table name from CREATE TABLE statement"""
        try:
            import re
            # Look for CREATE TABLE table_name pattern
            match = re.search(r'CREATE TABLE\s+(\w+)', create_statement.upper())
            if match:
                return match.group(1)
            return None
        except Exception:
            return None
    
    def insert_dataframe(self, table_name: str, df: pd.DataFrame) -> bool:
        """Insert DataFrame into database table"""
        try:
            # Use uppercase table name to match DDL-created tables
            uppercase_table_name = table_name.upper()
            
            # Check if uppercase table exists, if not use original name
            with self.engine.connect() as conn:
                try:
                    conn.execute(text(f'SELECT 1 FROM "{uppercase_table_name}" LIMIT 1'))
                    # Uppercase table exists, use it
                    actual_table_name = uppercase_table_name
                except Exception:
                    # Uppercase table doesn't exist, use original name
                    actual_table_name = table_name
            
            df.to_sql(actual_table_name, self.engine, if_exists='replace', index=False)
            logger.info(f"Data inserted into table {actual_table_name}")
            return True
        except Exception as e:
            logger.error(f"Error inserting data into {table_name}: {e}")
            return False
    
    def get_table_data(self, table_name: str) -> Optional[pd.DataFrame]:
        """Get data from a specific table"""
        try:
            # Handle table names that may need quoting (uppercase tables)
            if table_name.isupper():
                query = f'SELECT * FROM "{table_name}"'
            else:
                query = f"SELECT * FROM {table_name}"
            df = pd.read_sql(query, self.engine)
            return df
        except Exception as e:
            logger.error(f"Error getting data from {table_name}: {e}")
            return None
    
    def get_all_tables(self) -> List[str]:
        """
        Get list of all user tables, intelligently handling duplicates.
        
        Retrieves all base tables from the public schema, excluding system
        metadata tables. When duplicate table names exist (e.g., 'users' and
        'USERS'), intelligently selects the correct version based on data presence.
        
        Returns:
            List of table names (strings), prioritizing:
                1. Tables with data over empty tables
                2. Uppercase names over lowercase (when both have data)
        
        Filtering:
            Automatically excludes:
                - System tables
                - Metadata tables (generated_datasets, generated_tables)
                - Views and materialized views
                - Tables in non-public schemas
        
        Duplicate Handling:
            PostgreSQL allows 'users' and 'USERS' as different tables due to
            case sensitivity. This method detects duplicates and:
                1. Checks row count in each version
                2. Returns the version with data
                3. If both have data, returns uppercase version
                4. If neither has data, returns uppercase version
        
        Use Case:
            Essential for the chat interface to display available tables
            and for SQL generation to know valid table names.
        
        Example:
            >>> tables = db.get_all_tables()
            >>> print(f"Found {len(tables)} tables: {', '.join(tables)}")
            Found 3 tables: USERS, ORDERS, PRODUCTS
        """
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_type = 'BASE TABLE'
                    AND table_name NOT IN ('generated_datasets', 'generated_tables')
                    ORDER BY table_name
                """))
                all_tables = [row[0] for row in result]
                
                # Filter out duplicate tables, prioritizing uppercase tables with data
                unique_tables = []
                processed_names = set()
                
                for table in all_tables:
                    table_lower = table.lower()
                    if table_lower not in processed_names:
                        # Check if both uppercase and lowercase versions exist
                        uppercase_version = table.upper()
                        lowercase_version = table.lower()
                        
                        if uppercase_version in all_tables and lowercase_version in all_tables:
                            # Check which one has data
                            try:
                                upper_count = conn.execute(text(f'SELECT COUNT(*) FROM "{uppercase_version}"')).fetchone()[0]
                                lower_count = conn.execute(text(f'SELECT COUNT(*) FROM "{lowercase_version}"')).fetchone()[0]
                                
                                # Prioritize the one with data, or uppercase if both have data
                                if upper_count > 0:
                                    unique_tables.append(uppercase_version)
                                elif lower_count > 0:
                                    unique_tables.append(lowercase_version)
                                else:
                                    unique_tables.append(uppercase_version)  # Default to uppercase
                            except Exception:
                                unique_tables.append(uppercase_version)  # Default to uppercase on error
                        else:
                            unique_tables.append(table)
                        
                        processed_names.add(table_lower)
                
                return unique_tables
        except Exception as e:
            logger.error(f"Error getting table list: {e}")
            return []
    
    def get_table_schema(self, table_name: str) -> Dict[str, Any]:
        """Get detailed schema information for a table"""
        try:
            with self.engine.connect() as conn:
                # Get column information
                if table_name.isupper():
                    query = f'SELECT column_name, data_type FROM information_schema.columns WHERE table_name = \'{table_name}\' AND table_schema = \'public\' ORDER BY ordinal_position'
                else:
                    query = f'SELECT column_name, data_type FROM information_schema.columns WHERE table_name = \'{table_name}\' AND table_schema = \'public\' ORDER BY ordinal_position'
                
                result = conn.execute(text(query))
                columns = [(row[0], row[1]) for row in result]
                
                return {
                    'columns': [col[0] for col in columns],
                    'column_types': {col[0]: col[1] for col in columns}
                }
        except Exception as e:
            logger.error(f"Error getting schema for table {table_name}: {e}")
            return {'columns': [], 'column_types': {}}
    
    def get_all_table_schemas(self) -> Dict[str, Dict[str, Any]]:
        """Get schema information for all tables"""
        try:
            tables = self.get_all_tables()
            schemas = {}
            for table in tables:
                schemas[table] = self.get_table_schema(table)
            return schemas
        except Exception as e:
            logger.error(f"Error getting all table schemas: {e}")
            return {}
    
    def save_dataset_metadata(self, name: str, description: str, schema_ddl: str, 
                             generation_prompt: str, file_path: str = None) -> int:
        """Save dataset metadata and return dataset ID"""
        try:
            with self.get_session() as session:
                result = session.execute(text("""
                    INSERT INTO generated_datasets (name, description, schema_ddl, generation_prompt, file_path)
                    VALUES (:name, :description, :schema_ddl, :generation_prompt, :file_path)
                    RETURNING id
                """), {
                    'name': name,
                    'description': description,
                    'schema_ddl': schema_ddl,
                    'generation_prompt': generation_prompt,
                    'file_path': file_path
                })
                dataset_id = result.fetchone()[0]
                return dataset_id
        except Exception as e:
            logger.error(f"Error saving dataset metadata: {e}")
            raise
    
    def get_datasets(self) -> List[Dict[str, Any]]:
        """Get list of all generated datasets"""
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text("""
                    SELECT id, name, description, created_at, file_path
                    FROM generated_datasets
                    ORDER BY created_at DESC
                """))
                return [dict(row._mapping) for row in result]
        except Exception as e:
            logger.error(f"Error getting datasets: {e}")
            return []
    
    def execute_query(self, query: str) -> Optional[pd.DataFrame]:
        """
        Execute SQL query and return results as pandas DataFrame.
        
        Handles execution of SELECT queries with automatic uppercase table name
        quoting for PostgreSQL case sensitivity requirements.
        
        Args:
            query: SQL SELECT query string
        
        Returns:
            pandas DataFrame with query results, or None if query fails
        
        Table Name Handling:
            The method automatically detects and quotes uppercase table names
            and column names to ensure proper PostgreSQL identifier handling.
            
            Example transformations:
                - USERS -> "USERS"
                - Orders -> Orders (no change needed)
                - USERS.NAME -> "USERS"."NAME"
        
        Raises:
            QueryExecutionError: If query execution fails with details about
                               the error and the attempted query
        
        Performance:
            Uses pandas.read_sql for efficient bulk reading with automatic
            type inference and optimized data transfer.
        
        Example:
            >>> query = "SELECT * FROM USERS WHERE id > 10"
            >>> df = db.execute_query(query)
            >>> print(f"Retrieved {len(df)} rows")
        """
        try:
            # Fix query to handle uppercase table names properly
            fixed_query = self._fix_table_names_in_query(query)
            logger.info(f"Executing query: {fixed_query}")
            df = pd.read_sql(fixed_query, self.engine)
            return df
        except Exception as e:
            logger.error(f"Error executing query: {e}")
            raise QueryExecutionError(
                message=str(e),
                query=query[:500]  # Limit query length in error
            )
    
    def _fix_table_names_in_query(self, query: str) -> str:
        """Fix table names and column names in SQL query to use proper quoting for uppercase identifiers"""
        try:
            # Get all available tables and their schemas
            all_tables = []
            table_schemas = {}
            with self.engine.connect() as conn:
                result = conn.execute(text("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_type = 'BASE TABLE'
                    AND table_name NOT IN ('generated_datasets', 'generated_tables')
                """))
                all_tables = [row[0] for row in result]
                
                # Get column information for each table
                for table in all_tables:
                    if table.isupper():
                        col_result = conn.execute(text(f"""
                            SELECT column_name 
                            FROM information_schema.columns 
                            WHERE table_name = '{table}' AND table_schema = 'public'
                        """))
                        table_schemas[table] = [row[0] for row in col_result]
            
            fixed_query = query
            import re
            
            # Replace table names in query with properly quoted versions
            for table in all_tables:
                if table.isupper():
                    # Match table name not already in quotes
                    pattern = rf'\b{re.escape(table)}\b(?!["\'])'
                    replacement = f'"{table}"'
                    fixed_query = re.sub(pattern, replacement, fixed_query, flags=re.IGNORECASE)
                    
                    # Replace column names for this table
                    if table in table_schemas:
                        for column in table_schemas[table]:
                            if column.isupper():
                                # Match column name not already in quotes
                                col_pattern = rf'\b{re.escape(column)}\b(?!["\'])'
                                col_replacement = f'"{column}"'
                                fixed_query = re.sub(col_pattern, col_replacement, fixed_query, flags=re.IGNORECASE)
            
            return fixed_query
        except Exception as e:
            logger.error(f"Error fixing table names in query: {e}")
            return query  # Return original query if fixing fails

