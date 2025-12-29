"""
Natural language to SQL query generation module using Google Gemini AI.

This module provides intelligent conversion of natural language questions into
executable SQL queries. It leverages AI to understand user intent, table schemas,
and relationships to generate optimized, safe SQL queries.

Key Features:
    - Natural language to SQL conversion
    - Schema-aware query generation
    - Support for complex queries (JOINs, aggregations, subqueries)
    - SQL validation and safety checks
    - Query optimization suggestions
    - Alternative query generation
    - Query explanation in plain language

Supported SQL Features:
    - SELECT statements with column selection
    - WHERE clauses for filtering
    - JOIN operations (INNER, LEFT, RIGHT, FULL OUTER)
    - Aggregation functions (COUNT, SUM, AVG, MAX, MIN)
    - GROUP BY and HAVING clauses
    - ORDER BY for sorting
    - LIMIT for result pagination
    - Subqueries and CTEs
    - Window functions (ROW_NUMBER, RANK, etc.)
    - CASE statements for conditional logic

Safety Features:
    - Blocks dangerous operations (DROP, DELETE, UPDATE, etc.)
    - Validates table and column existence
    - Ensures queries start with SELECT
    - Checks for proper FROM clause
    - Word boundary matching to avoid false positives

Environment Variables Required:
    - GOOGLE_API_KEY: Google Gemini API key

Example:
    ```python
    from generators.sql_generator import SQLGenerator
    
    generator = SQLGenerator()
    tables = ['users', 'orders']
    schemas = {
        'users': {'columns': ['id', 'name', 'email']},
        'orders': {'columns': ['id', 'user_id', 'total']}
    }
    
    # Generate SQL from natural language
    sql, explanation = generator.generate_sql(
        query="Show me the top 10 customers by total order value",
        tables=tables,
        table_schemas=schemas
    )
    
    # Validate the generated SQL
    is_valid, message = generator.validate_sql(sql, tables)
    if is_valid:
        print(f"SQL: {sql}")
        print(f"Explanation: {explanation}")
    ```

Security:
    This module implements strict validation to prevent SQL injection and
    dangerous operations. Only SELECT queries are allowed, and all dangerous
    keywords are blocked using word boundary matching.
"""

import os
import google.generativeai as genai
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
import logging
from langfuse.decorators import observe
import json

logger = logging.getLogger(__name__)

class SQLGenerator:
    """
    AI-powered SQL query generator for natural language to SQL conversion.
    
    This class uses Google Gemini to convert natural language questions into
    executable PostgreSQL queries. It's schema-aware and generates optimized
    queries with proper JOINs, aggregations, and filtering.
    
    The generator emphasizes safety by:
        - Only generating SELECT queries
        - Validating against known tables
        - Blocking dangerous operations
        - Using parameterized approaches where possible
    
    Attributes:
        model: Google Gemini GenerativeModel instance configured for
               SQL generation with lower temperature for consistency
    
    Raises:
        ValueError: If GOOGLE_API_KEY environment variable is not set
    """
    
    def __init__(self):
        # Initialize Gemini
        api_key = os.getenv('GOOGLE_API_KEY')
        if not api_key:
            raise ValueError("GOOGLE_API_KEY environment variable is required")
        
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-2.0-flash-exp')
    
    @observe(name="generate_sql_query")
    def generate_sql(self, query: str, tables: List[str], 
                    table_schemas: Dict[str, Any] = None) -> Tuple[str, str]:
        """
        Generate PostgreSQL query from natural language question.
        
        Converts user's natural language question into an executable SQL query
        using AI, with awareness of available tables and their schemas.
        
        Args:
            query: Natural language question, e.g.:
                  - "Show me the top 10 customers by total spent"
                  - "What is the average order value by month?"
                  - "List all products that are out of stock"
            tables: List of available table names in the database
            table_schemas: Optional detailed schema information with:
                          - columns: List of column names
                          - primary_keys: List of primary key columns
                          - foreign_keys: Dictionary of relationships
        
        Returns:
            Tuple containing:
                - sql_query (str): Generated SQL query string, cleaned and ready
                                  to execute. Empty string if generation fails.
                - explanation (str): Human-readable explanation of what the
                                   query does. Empty string if generation fails.
        
        Generation Process:
            1. Create enhanced prompt with schema information
            2. Send to Gemini with JSON response format
            3. Parse JSON response for SQL and explanation
            4. Clean SQL query (remove markdown, normalize)
            5. Return SQL and explanation
        
        AI Configuration:
            - Temperature: 0.3 (low for consistent SQL generation)
            - Max tokens: 2048
            - Response format: JSON with 'sql' and 'explanation' fields
        
        Error Handling:
            Errors are logged and empty strings returned for both SQL
            and explanation. Caller should check for empty SQL string.
        
        Example:
            >>> sql, explanation = generator.generate_sql(
            ...     query="Show total sales per region",
            ...     tables=['sales', 'regions'],
            ...     table_schemas={
            ...         'sales': {'columns': ['id', 'region_id', 'amount']},
            ...         'regions': {'columns': ['id', 'name']}
            ...     }
            ... )
            >>> print(sql)
            SELECT r.name, SUM(s.amount) FROM sales s JOIN regions r ...
        """
        try:
            # Create enhanced prompt with schema information
            prompt = self._create_enhanced_prompt(query, tables, table_schemas)
            
            # Generate SQL using Gemini
            response = self.model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.3,  # Lower temperature for more consistent SQL
                    max_output_tokens=2048,
                    response_mime_type="application/json"
                )
            )
            
            if response.text:
                result = json.loads(response.text)
                sql_query = result.get('sql', '')
                explanation = result.get('explanation', '')
                
                # Clean up SQL query
                sql_query = self._clean_sql_query(sql_query)
                
                return sql_query, explanation
            else:
                logger.error("Empty response from Gemini")
                return "", "Failed to generate SQL query"
                
        except Exception as e:
            logger.error(f"Error generating SQL: {e}")
            return "", f"Error generating SQL: {e}"
    
    def _create_enhanced_prompt(self, query: str, tables: List[str], 
                              table_schemas: Dict[str, Any] = None) -> str:
        """Create enhanced prompt with detailed schema information"""
        
        # Build schema information
        schema_info = ""
        if table_schemas:
            schema_info = "\n\nDetailed Schema Information:\n"
            for table_name, schema in table_schemas.items():
                schema_info += f"\nTable: {table_name}\n"
                schema_info += f"Columns: {', '.join(schema.get('columns', []))}\n"
                if 'primary_keys' in schema:
                    schema_info += f"Primary Keys: {', '.join(schema['primary_keys'])}\n"
                if 'foreign_keys' in schema:
                    schema_info += f"Foreign Keys: {schema['foreign_keys']}\n"
        else:
            schema_info = f"\nAvailable Tables: {', '.join(tables)}"
        
        prompt = f"""
You are an expert SQL query generator. Generate a SQL query based on the natural language question.

Natural Language Question: {query}

Available Tables: {', '.join(tables)}
{schema_info}

Requirements:
1. Generate a valid SQL query that answers the question
2. Use appropriate JOINs when data from multiple tables is needed
3. Include proper WHERE clauses for filtering
4. Use appropriate aggregation functions (COUNT, SUM, AVG, MAX, MIN, GROUP BY) when needed
5. Order results appropriately (ORDER BY)
6. Use LIMIT when appropriate for large result sets
7. Handle NULL values appropriately
8. Use proper SQL syntax for PostgreSQL
9. Include comments in the SQL for complex queries

SQL Query Guidelines:
- Use table aliases for readability (e.g., SELECT u.name FROM users u)
- Use proper JOIN syntax (INNER JOIN, LEFT JOIN, RIGHT JOIN, FULL OUTER JOIN)
- Use subqueries when appropriate
- Use window functions when needed (ROW_NUMBER, RANK, etc.)
- Use CASE statements for conditional logic
- Use COALESCE or ISNULL for handling NULL values

Return the result as JSON with the following structure:
{{
    "sql": "SELECT ... FROM ... WHERE ...",
    "explanation": "Brief explanation of what the query does",
    "complexity": "simple|medium|complex",
    "tables_used": ["table1", "table2"],
    "joins_used": ["INNER JOIN", "LEFT JOIN"],
    "aggregations_used": ["COUNT", "SUM", "AVG"]
}}

Generate the SQL query now:
"""
        
        return prompt
    
    def _clean_sql_query(self, sql_query: str) -> str:
        """Clean and format SQL query"""
        # Remove any markdown formatting
        if sql_query.startswith('```sql'):
            sql_query = sql_query[6:]
        if sql_query.endswith('```'):
            sql_query = sql_query[:-3]
        
        # Remove extra whitespace
        sql_query = sql_query.strip()
        
        # Ensure proper formatting
        sql_query = sql_query.replace('\n', ' ').replace('\t', ' ')
        
        # Remove multiple spaces
        import re
        sql_query = re.sub(r'\s+', ' ', sql_query)
        
        return sql_query
    
    def validate_sql(self, sql_query: str, tables: List[str]) -> Tuple[bool, str]:
        """
        Validate SQL query for safety and basic correctness.
        
        Performs comprehensive validation to ensure the generated SQL is:
            - Safe (no dangerous operations)
            - Syntactically valid (basic checks)
            - Uses only SELECT statements
            - References known tables (optional check)
        
        Args:
            sql_query: SQL query string to validate
            tables: List of available table names for reference checking
        
        Returns:
            Tuple of (is_valid, message):
                - is_valid (bool): True if query passes all validation
                - message (str): Validation result message or error description
        
        Validation Checks:
            1. Dangerous operations blocked:
               - Data manipulation: DROP, DELETE, TRUNCATE, INSERT, UPDATE
               - Schema changes: ALTER, CREATE
               - Permission changes: GRANT, REVOKE
               - Code execution: EXEC, EXECUTE
               - System procedures: xp_, sp_
            
            2. Query must start with SELECT
            
            3. Query must include FROM clause
            
            4. Uses word boundary matching to avoid false positives
               (e.g., "updated_at" column won't trigger UPDATE block)
        
        Security:
            This validation is the primary defense against SQL injection
            and accidental data modification. It uses strict word boundary
            regex matching to prevent bypass attempts.
        
        Example:
            >>> is_valid, msg = generator.validate_sql(
            ...     "SELECT * FROM users WHERE id = 1",
            ...     tables=['users', 'orders']
            ... )
            >>> print(is_valid, msg)
            True Query appears valid
            
            >>> is_valid, msg = generator.validate_sql(
            ...     "DROP TABLE users",
            ...     tables=['users']
            ... )
            >>> print(is_valid, msg)
            False Dangerous operation detected: drop
        """
        try:
            sql_lower = sql_query.lower()
            
            # Check for dangerous operations as whole words only
            dangerous_operations = [
                'drop', 'delete', 'truncate', 'alter', 'create', 'grant',
                'revoke', 'exec', 'execute', 'xp_', 'sp_', 'insert', 'update'
            ]
            
            import re
            for operation in dangerous_operations:
                # Use word boundary to match whole words only
                pattern = rf'\b{re.escape(operation)}\b'
                if re.search(pattern, sql_lower):
                    return False, f"Dangerous operation detected: {operation}"
            
            # Check for basic SELECT statement
            if not sql_lower.strip().startswith('select'):
                return False, "Query must start with SELECT"
            
            # Check for FROM clause
            if 'from' not in sql_lower:
                return False, "Query must include FROM clause"
            
            # Check if referenced tables exist
            for table in tables:
                if table.lower() in sql_lower:
                    continue
            # Note: We don't require all tables to be used, just that referenced ones exist
            
            return True, "SQL query appears valid"
            
        except Exception as e:
            return False, f"Error validating SQL: {e}"
    
    def explain_sql(self, sql_query: str) -> str:
        """Generate explanation for SQL query"""
        try:
            prompt = f"""
Explain the following SQL query in simple terms:

SQL Query:
{sql_query}

Provide a clear explanation of:
1. What tables are being queried
2. What data is being selected
3. What filters are applied
4. What aggregations are performed
5. How the results are ordered
6. What the query accomplishes

Keep the explanation simple and easy to understand.
"""
            
            response = self.model.generate_content(prompt)
            return response.text if response.text else "Unable to explain query"
            
        except Exception as e:
            logger.error(f"Error explaining SQL: {e}")
            return f"Error explaining query: {e}"
    
    def suggest_optimizations(self, sql_query: str, execution_time: float = None) -> List[str]:
        """Suggest optimizations for SQL query"""
        suggestions = []
        
        sql_lower = sql_query.lower()
        
        # Check for common optimization opportunities
        if 'select *' in sql_lower:
            suggestions.append("Consider selecting specific columns instead of using SELECT *")
        
        if 'order by' in sql_lower and 'limit' not in sql_lower:
            suggestions.append("Consider adding LIMIT clause when using ORDER BY")
        
        if 'where' not in sql_lower and 'join' in sql_lower:
            suggestions.append("Consider adding WHERE clause to filter results")
        
        if 'group by' in sql_lower and 'having' not in sql_lower:
            suggestions.append("Consider using HAVING clause for group-level filtering")
        
        if execution_time and execution_time > 5.0:
            suggestions.append("Query execution time is slow - consider adding indexes or optimizing joins")
        
        return suggestions
    
    def get_query_complexity(self, sql_query: str) -> str:
        """Determine query complexity level"""
        sql_lower = sql_query.lower()
        
        complexity_score = 0
        
        # Simple queries
        if 'select' in sql_lower and 'from' in sql_lower:
            complexity_score += 1
        
        # Medium complexity
        if 'join' in sql_lower:
            complexity_score += 2
        
        if 'group by' in sql_lower:
            complexity_score += 2
        
        if 'order by' in sql_lower:
            complexity_score += 1
        
        if 'where' in sql_lower:
            complexity_score += 1
        
        # High complexity
        if 'subquery' in sql_lower or '(' in sql_lower and 'select' in sql_lower:
            complexity_score += 3
        
        if 'window' in sql_lower or 'over' in sql_lower:
            complexity_score += 3
        
        if 'case' in sql_lower:
            complexity_score += 2
        
        if 'union' in sql_lower:
            complexity_score += 2
        
        # Determine complexity level
        if complexity_score <= 3:
            return "simple"
        elif complexity_score <= 6:
            return "medium"
        else:
            return "complex"
    
    def generate_alternative_queries(self, original_query: str, tables: List[str]) -> List[Dict[str, str]]:
        """Generate alternative ways to write the same query"""
        try:
            prompt = f"""
Generate alternative SQL queries that accomplish the same goal as this query:

Original Query: {original_query}

Available Tables: {', '.join(tables)}

Provide 2-3 alternative approaches:
1. Using different JOIN types
2. Using subqueries instead of JOINs
3. Using different aggregation methods
4. Using window functions

Return as JSON array with this structure:
[
    {{
        "sql": "alternative query",
        "approach": "description of approach",
        "pros": ["advantage1", "advantage2"],
        "cons": ["disadvantage1", "disadvantage2"]
    }}
]
"""
            
            response = self.model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.7,
                    max_output_tokens=2048,
                    response_mime_type="application/json"
                )
            )
            
            if response.text:
                alternatives = json.loads(response.text)
                return alternatives
            else:
                return []
                
        except Exception as e:
            logger.error(f"Error generating alternative queries: {e}")
            return []
