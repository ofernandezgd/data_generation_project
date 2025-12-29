"""
Synthetic data generation module using Google Gemini AI.

This module provides AI-powered synthetic data generation that creates realistic,
schema-compliant data for database tables. It uses Google's Gemini 2.0 Flash model
to generate contextually appropriate data based on table schemas and custom instructions.

Key Features:
    - AI-powered realistic data generation
    - Schema-aware generation (respects data types, constraints, foreign keys)
    - Custom generation prompts for domain-specific data
    - Automatic JSON cleaning and validation
    - Fallback generation for reliability
    - Data type validation and fixing
    - Support for modification of existing data
    - Langfuse integration for monitoring

The generator handles complex scenarios including:
    - Foreign key relationships
    - Primary key generation
    - NOT NULL constraints
    - Default values
    - Custom data formats (emails, names, dates, etc.)
    - Large dataset generation (up to 10,000+ rows)

Environment Variables Required:
    - GOOGLE_API_KEY: Google Gemini API key (required)
    - LANGFUSE_PUBLIC_KEY: Langfuse monitoring key (optional)
    - LANGFUSE_SECRET_KEY: Langfuse monitoring secret (optional)
    - LANGFUSE_HOST: Langfuse server URL (optional)

Example:
    ```python
    from parsers.ddl_parser import DDLSchemaParser
    from generators.data_generator import SyntheticDataGenerator
    
    # Parse schema
    parser = DDLSchemaParser()
    tables = parser.parse_ddl(ddl_content)
    
    # Generate data
    generator = SyntheticDataGenerator()
    data = generator.generate_data(
        tables,
        generation_prompt="Generate e-commerce customer data",
        temperature=0.7,
        rows_per_table=1000
    )
    
    # Access generated data
    for table_name, df in data.items():
        print(f"{table_name}: {len(df)} rows")
    ```

Error Handling:
    The generator implements multiple fallback strategies:
    1. Primary: AI-generated data with JSON validation
    2. Secondary: Aggressive JSON repair
    3. Tertiary: Rule-based fallback data generation
    
    This ensures data generation succeeds even when AI responses are malformed.
"""

import os
import json
import pandas as pd
import google.generativeai as genai
from typing import Dict, List, Any, Optional
import logging
from langfuse import Langfuse
from langfuse.decorators import observe
import time
import random
from datetime import datetime, timedelta
from core.exceptions import ConfigurationError, APIError, DataGenerationError

logger = logging.getLogger(__name__)

class SyntheticDataGenerator:
    """
    AI-powered synthetic data generator using Google Gemini 2.0 Flash.
    
    This class orchestrates the generation of realistic synthetic data for database
    tables using AI. It handles the complete pipeline from schema analysis to
    validated DataFrame output.
    
    The generator uses advanced prompt engineering to ensure:
        - Schema compliance (data types, constraints, keys)
        - Realistic data patterns (names, emails, addresses)
        - Referential integrity (foreign key relationships)
        - Data quality (no NULL violations, proper formats)
    
    Attributes:
        model: Google Gemini GenerativeModel instance
        langfuse: Optional Langfuse client for monitoring and tracing
    
    Generation Pipeline:
        1. Schema analysis and prompt creation
        2. AI-powered data generation
        3. JSON response cleaning and parsing
        4. Data type validation and fixing
        5. Constraint validation (NOT NULL, keys)
        6. Fallback generation if needed
    
    Raises:
        ConfigurationError: If GOOGLE_API_KEY is not configured
        APIError: If Gemini API initialization fails
    """
    
    def __init__(self):
        # Initialize Gemini
        api_key = os.getenv('GOOGLE_API_KEY')
        if not api_key:
            raise ConfigurationError(
                message="GOOGLE_API_KEY not found in environment",
                missing_var="GOOGLE_API_KEY"
            )
        
        try:
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel('gemini-2.0-flash-exp')
        except Exception as e:
            raise APIError(
                message=f"Failed to initialize Gemini API: {str(e)}",
                api_name="Google Gemini"
            )
        
        # Initialize Langfuse
        try:
            self.langfuse = Langfuse(
                public_key=os.getenv('LANGFUSE_PUBLIC_KEY'),
                secret_key=os.getenv('LANGFUSE_SECRET_KEY'),
                host=os.getenv('LANGFUSE_HOST', 'https://cloud.langfuse.com')
            )
        except Exception as e:
            logger.warning(f"Langfuse initialization failed: {e}")
    
    @observe(name="generate_synthetic_data")
    def generate_data(self, tables: List[Any], generation_prompt: str = "", 
                     temperature: float = 0.7, rows_per_table: int = 1000) -> Dict[str, pd.DataFrame]:
        """
        Generate realistic synthetic data for multiple related tables.
        
        This is the main entry point for data generation. It processes each table
        sequentially, generating schema-compliant data with proper relationships.
        
        Args:
            tables: List of Table objects from DDLSchemaParser containing
                   complete schema information (columns, types, constraints)
            generation_prompt: Custom instructions for data generation, e.g.,
                             "Generate data for a B2B SaaS company" or
                             "Create realistic healthcare patient records"
            temperature: AI generation temperature controlling randomness:
                        - 0.0-0.3: Deterministic, consistent patterns
                        - 0.4-0.7: Balanced (recommended)
                        - 0.8-1.0: Highly random and creative
            rows_per_table: Target number of rows per table (1-10000)
        
        Returns:
            Dictionary mapping table names (str) to pandas DataFrames containing
            the generated data. Tables that fail generation may be omitted or
            will contain fallback data.
        
        Process Flow:
            For each table:
            1. Generate data using AI with schema-aware prompts
            2. Validate and clean JSON response
            3. Convert to DataFrame
            4. Validate data types and constraints
            5. Apply fallback generation if needed
            6. Return successfully generated data
        
        Generation Quality:
            - Respects foreign key relationships
            - Generates realistic data patterns (emails, names, dates)
            - Maintains referential integrity where possible
            - Handles complex data types (JSON, timestamps, UUIDs)
        
        Error Handling:
            Individual table failures don't stop the process. Failed tables
            receive fallback data or are logged and skipped. All errors are
            logged with details for debugging.
        
        Example:
            >>> generator = SyntheticDataGenerator()
            >>> data = generator.generate_data(
            ...     tables=parsed_tables,
            ...     generation_prompt="E-commerce customer data",
            ...     temperature=0.7,
            ...     rows_per_table=500
            ... )
            >>> print(f"Generated data for {len(data)} tables")
        """
        try:
            generated_data = {}
            
            # Generate data for each table
            for table in tables:
                logger.info(f"Generating data for table: {table.name}")
                
                # Generate data for this table
                table_data = self._generate_table_data(
                    table, generation_prompt, temperature, rows_per_table
                )
                
                if table_data is not None and not table_data.empty:
                    generated_data[table.name] = table_data
                    logger.info(f"Successfully generated {len(table_data)} rows for table: {table.name}")
                else:
                    logger.error(f"Failed to generate data for table: {table.name}")
                    # Try one more time with fallback
                    logger.info(f"Attempting final fallback for table: {table.name}")
                    fallback_data = self._generate_fallback_dataframe(table, rows_per_table)
                    if fallback_data is not None and not fallback_data.empty:
                        generated_data[table.name] = fallback_data
                        logger.info(f"Successfully generated fallback data for table: {table.name}")
            
            return generated_data
            
        except Exception as e:
            logger.error(f"Error generating synthetic data: {e}")
            return {}
    
    def _generate_table_data(self, table: Any, generation_prompt: str, 
                           temperature: float, rows_per_table: int) -> Optional[pd.DataFrame]:
        """Generate data for a single table"""
        try:
            # Create prompt for data generation
            prompt = self._create_data_generation_prompt(
                table, generation_prompt, rows_per_table
            )
            
            # Generate data using Gemini
            response = self.model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=temperature,
                    max_output_tokens=8192,
                    response_mime_type="application/json"
                )
            )
            
            # Parse response
            if response.text:
                try:
                    logger.info(f"Processing Gemini response for table {table.name} (length: {len(response.text)} chars)")
                    
                    # Clean the JSON response with advanced parsing
                    cleaned_text = self._clean_json_response(response.text)
                    logger.debug(f"Cleaned JSON for {table.name}: {cleaned_text[:200]}...")
                    
                    # Parse JSON
                    data_json = json.loads(cleaned_text)
                    logger.info(f"Successfully parsed JSON for {table.name}: {len(data_json)} records")
                    
                    # Validate JSON structure
                    if not isinstance(data_json, list):
                        logger.warning(f"Expected array but got {type(data_json)} for {table.name}, attempting conversion")
                        if isinstance(data_json, dict):
                            data_json = [data_json]
                        else:
                            raise ValueError(f"Invalid JSON structure: {type(data_json)}")
                    
                    # Check if we have data
                    if not data_json:
                        logger.warning(f"Empty data array for table {table.name}")
                        return self._generate_fallback_dataframe(table, rows_per_table)
                    
                    # Convert to DataFrame
                    df = pd.DataFrame(data_json)
                    logger.info(f"Created DataFrame for {table.name}: {df.shape[0]} rows, {df.shape[1]} columns")
                    
                    # Validate data types and constraints
                    df = self._validate_and_fix_data(df, table)
                    
                    return df
                    
                except json.JSONDecodeError as json_error:
                    logger.error(f"JSON parsing failed for table {table.name}: {json_error}")
                    logger.error(f"Raw response (first 500 chars): {response.text[:500]}")
                    logger.error(f"Cleaned response (first 500 chars): {cleaned_text[:500] if 'cleaned_text' in locals() else 'N/A'}")
                    
                    # Try one more time with even more aggressive cleaning
                    try:
                        logger.info(f"Attempting aggressive JSON repair for {table.name}")
                        repaired_json = self._aggressive_json_repair(response.text)
                        data_json = json.loads(repaired_json)
                        df = pd.DataFrame(data_json)
                        df = self._validate_and_fix_data(df, table)
                        logger.info(f"Successfully recovered data for {table.name} using aggressive repair")
                        return df
                    except Exception as repair_error:
                        logger.error(f"Aggressive repair also failed for {table.name}: {repair_error}")
                    
                    # Final fallback
                    return self._generate_fallback_dataframe(table, rows_per_table)
                    
                except Exception as parse_error:
                    logger.error(f"Unexpected error parsing data for table {table.name}: {parse_error}")
                    logger.error(f"Error type: {type(parse_error).__name__}")
                    return self._generate_fallback_dataframe(table, rows_per_table)
            else:
                logger.error(f"Empty response from Gemini for table {table.name}")
                return self._generate_fallback_dataframe(table, rows_per_table)
                
        except Exception as e:
            logger.error(f"Error generating data for table {table.name}: {e}")
            # Try to generate fallback data
            logger.info(f"Attempting fallback data generation for {table.name}")
            return self._generate_fallback_dataframe(table, rows_per_table)
    
    def _create_data_generation_prompt(self, table: Any, generation_prompt: str, 
                                     rows_per_table: int) -> str:
        """Create a detailed prompt for data generation"""
        
        # Build column descriptions
        column_descriptions = []
        foreign_keys = []
        
        for col in table.columns:
            col_desc = f"- {col.name}: {col.data_type.value}"
            if col.length:
                col_desc += f" (max length: {col.length})"
            if col.precision and col.scale:
                col_desc += f" (precision: {col.precision}, scale: {col.scale})"
            if not col.nullable:
                col_desc += " (NOT NULL)"
            if col.default_value:
                col_desc += f" (default: {col.default_value})"
            if col.is_primary_key:
                col_desc += " (PRIMARY KEY)"
            if col.is_foreign_key:
                col_desc += f" (FOREIGN KEY -> {col.foreign_table}.{col.foreign_column})"
                foreign_keys.append(f"{col.name} references {col.foreign_table}.{col.foreign_column}")
            
            column_descriptions.append(col_desc)
        
        # Build foreign key info section
        foreign_key_info = ""
        if foreign_keys:
            foreign_key_info = f"""
## FOREIGN KEY CONSTRAINTS:
{chr(10).join([f"- {fk}" for fk in foreign_keys])}
"""
        
        prompt = f"""
You are a professional synthetic data generator. Generate exactly {rows_per_table} realistic records for table '{table.name}'.

## TABLE SCHEMA:
{chr(10).join(column_descriptions)}

{foreign_key_info}

## GENERATION REQUIREMENTS:
{generation_prompt}

## CRITICAL JSON FORMAT REQUIREMENTS:
1. Return ONLY a valid JSON array - no explanations, no markdown, no comments
2. Each object must contain ALL columns from the schema above
3. Use proper JSON syntax: double quotes for strings, no trailing commas
4. Ensure all data types match the schema (strings in quotes, numbers without quotes, booleans as true/false)
5. Follow all constraints: NOT NULL, foreign keys, data lengths
6. Use realistic, diverse data that makes sense for the column purpose

## DATA QUALITY GUIDELINES:
- Use proper date formats: "YYYY-MM-DD" or "YYYY-MM-DD HH:MM:SS"
- Generate realistic names, emails, addresses, phone numbers
- Ensure foreign key values exist in referenced tables
- Use appropriate ranges for numeric values
- Make string data meaningful and varied
- For IDs: use sequential integers starting from 1
- For emails: use realistic formats like firstname.lastname@domain.com
- For names: use diverse, realistic full names
- For timestamps: use recent dates in ISO format

## EXAMPLE OUTPUT FORMAT:
[
  {{
    "id": 1,
    "name": "John Smith",
    "email": "john.smith@email.com",
    "created_at": "2024-01-15 10:30:00"
  }},
  {{
    "id": 2,
    "name": "Jane Doe", 
    "email": "jane.doe@email.com",
    "created_at": "2024-01-16 14:22:15"
  }}
]

GENERATE EXACTLY {rows_per_table} RECORDS AS VALID JSON ARRAY:
"""
        
        return prompt
    
    def _clean_json_response(self, response_text: str) -> str:
        """
        Advanced cleaning and repair of malformed JSON in AI responses.
        
        AI models sometimes generate JSON with markdown formatting, incomplete
        structures, or syntax errors. This method implements a multi-stage
        cleaning pipeline to salvage as much valid data as possible.
        
        Args:
            response_text: Raw text response from Gemini API
        
        Returns:
            Cleaned JSON string ready for parsing
        
        Cleaning Stages:
            1. Remove markdown code blocks (```json, ```)
            2. Extract JSON array/object from surrounding text
            3. Fix common JSON syntax errors (quotes, commas, brackets)
            4. Repair incomplete structures
            5. Validate and attempt aggressive repair if needed
        
        Common Fixes:
            - Strips markdown code fences
            - Converts single quotes to double quotes
            - Removes trailing commas
            - Balances brackets and braces
            - Removes comments
            - Fixes unescaped quotes in strings
        
        Fallback:
            If all cleaning fails, returns empty JSON array "[]"
        
        Example:
            >>> response = '```json\\n[{"name": "test"}]\\n```'
            >>> cleaned = self._clean_json_response(response)
            >>> print(cleaned)
            '[{"name": "test"}]'
        """
        try:
            import re
            original_text = response_text
            
            # Step 1: Remove markdown formatting
            response_text = self._remove_markdown_formatting(response_text)
            
            # Step 2: Extract JSON array/object
            response_text = self._extract_json_content(response_text)
            
            # Step 3: Fix common JSON syntax issues
            response_text = self._fix_json_syntax(response_text)
            
            # Step 4: Validate and repair structure
            response_text = self._repair_json_structure(response_text)
            
            # Step 5: Final validation attempt
            try:
                json.loads(response_text)
                return response_text
            except json.JSONDecodeError:
                # If all else fails, try aggressive repair
                return self._aggressive_json_repair(original_text)
                
        except Exception as e:
            logger.error(f"Error cleaning JSON response: {e}")
            return response_text
    
    def _remove_markdown_formatting(self, text: str) -> str:
        """Remove markdown code blocks and formatting"""
        import re
        
        # Remove markdown code blocks
        text = re.sub(r'```(?:json)?\s*', '', text)
        text = re.sub(r'```\s*$', '', text)
        
        # Remove any explanatory text before JSON
        lines = text.split('\n')
        json_start = -1
        for i, line in enumerate(lines):
            if line.strip().startswith('[') or line.strip().startswith('{'):
                json_start = i
                break
        
        if json_start >= 0:
            text = '\n'.join(lines[json_start:])
        
        return text.strip()
    
    def _extract_json_content(self, text: str) -> str:
        """Extract JSON array or object from text"""
        import re
        
        # Look for JSON array first
        array_match = re.search(r'\[.*\]', text, re.DOTALL)
        if array_match:
            return self._balance_brackets(array_match.group(0), '[', ']')
        
        # Look for JSON object
        object_match = re.search(r'\{.*\}', text, re.DOTALL)
        if object_match:
            return self._balance_brackets(object_match.group(0), '{', '}')
        
        return text
    
    def _balance_brackets(self, text: str, open_char: str, close_char: str) -> str:
        """Balance brackets in JSON text"""
        bracket_count = 0
        end_pos = len(text)
        
        for i, char in enumerate(text):
            if char == open_char:
                bracket_count += 1
            elif char == close_char:
                bracket_count -= 1
                if bracket_count == 0:
                    end_pos = i + 1
                    break
        
        return text[:end_pos]
    
    def _fix_json_syntax(self, text: str) -> str:
        """Fix common JSON syntax issues"""
        import re
        
        # Fix single quotes to double quotes (but not inside strings)
        text = self._fix_quotes(text)
        
        # Remove trailing commas
        text = re.sub(r',(\s*[}\]])', r'\1', text)
        
        # Fix missing commas between objects/arrays
        text = re.sub(r'}\s*{', '},{', text)
        text = re.sub(r']\s*\[', '],[', text)
        
        # Fix unescaped quotes in strings
        text = self._fix_unescaped_quotes(text)
        
        # Remove comments
        text = re.sub(r'//.*$', '', text, flags=re.MULTILINE)
        text = re.sub(r'/\*.*?\*/', '', text, flags=re.DOTALL)
        
        return text
    
    def _fix_quotes(self, text: str) -> str:
        """Fix single quotes to double quotes while preserving string content"""
        import re
        
        # Replace single quotes with double quotes, but be careful about apostrophes
        result = []
        in_string = False
        string_char = None
        i = 0
        
        while i < len(text):
            char = text[i]
            
            if not in_string:
                if char in ['"', "'"]:
                    in_string = True
                    string_char = char
                    result.append('"')  # Always use double quotes
                else:
                    result.append(char)
            else:
                if char == string_char and (i == 0 or text[i-1] != '\\'):
                    in_string = False
                    string_char = None
                    result.append('"')
                else:
                    result.append(char)
            
            i += 1
        
        return ''.join(result)
    
    def _fix_unescaped_quotes(self, text: str) -> str:
        """Fix unescaped quotes inside strings"""
        import re
        
        # Find strings and escape internal quotes
        def fix_string(match):
            content = match.group(1)
            # Escape any unescaped quotes
            content = re.sub(r'(?<!\\)"', r'\\"', content)
            return f'"{content}"'
        
        # Match strings and fix them
        text = re.sub(r'"([^"\\]*(\\.[^"\\]*)*)"', fix_string, text)
        
        return text
    
    def _repair_json_structure(self, text: str) -> str:
        """Repair JSON structure issues"""
        import re
        
        # Ensure we have a proper array structure
        text = text.strip()
        if not text.startswith('['):
            # Try to wrap in array if it looks like objects
            if text.startswith('{'):
                text = f'[{text}]'
        
        # Fix incomplete objects at the end
        if text.endswith(','):
            text = text[:-1]
        
        # Try to close unclosed brackets
        open_brackets = text.count('[') - text.count(']')
        open_braces = text.count('{') - text.count('}')
        
        text += ']' * open_brackets
        text += '}' * open_braces
        
        return text
    
    def _aggressive_json_repair(self, text: str) -> str:
        """Last resort: aggressive JSON repair"""
        import re
        
        # Extract anything that looks like JSON objects
        objects = re.findall(r'\{[^{}]*\}', text)
        
        if objects:
            # Try to create a valid array from found objects
            repaired_objects = []
            for obj in objects:
                try:
                    # Try to parse each object
                    json.loads(obj)
                    repaired_objects.append(obj)
                except:
                    # Skip invalid objects
                    continue
            
            if repaired_objects:
                return '[' + ','.join(repaired_objects) + ']'
        
        # If all else fails, return empty array
        logger.warning("Could not repair JSON, returning empty array")
        return '[]'
    
    def _generate_fallback_dataframe(self, table: Any, rows_per_table: int) -> Optional[pd.DataFrame]:
        """Generate fallback DataFrame when AI generation fails"""
        try:
            fallback_data = self._generate_fallback_data(table, rows_per_table)
            df = pd.DataFrame(fallback_data)
            df = self._validate_and_fix_data(df, table)
            return df
        except Exception as e:
            logger.error(f"Failed to generate fallback DataFrame for {table.name}: {e}")
            return None

    def _generate_fallback_data(self, table: Any, rows_per_table: int) -> List[Dict[str, Any]]:
        """Generate simple fallback data when AI generation fails"""
        fallback_data = []
        
        for i in range(rows_per_table):
            row = {}
            
            for col in table.columns:
                if col.is_primary_key:
                    # Generate sequential IDs
                    row[col.name] = i + 1
                elif col.is_foreign_key:
                    # Generate random foreign key references
                    row[col.name] = random.randint(1, max(10, rows_per_table // 2))
                elif col.data_type.value == 'VARCHAR':
                    # Generate simple text data
                    if 'name' in col.name.lower():
                        row[col.name] = f"{col.name}_{i+1}"
                    elif 'email' in col.name.lower():
                        row[col.name] = f"user{i+1}@example.com"
                    elif 'description' in col.name.lower():
                        row[col.name] = f"Description for {col.name} {i+1}"
                    else:
                        row[col.name] = f"Value_{i+1}"
                elif col.data_type.value == 'INTEGER':
                    # Generate random integers
                    row[col.name] = random.randint(1, 1000)
                elif col.data_type.value == 'DECIMAL':
                    # Generate random decimals
                    row[col.name] = round(random.uniform(1.0, 1000.0), 2)
                elif col.data_type.value == 'BOOLEAN':
                    # Generate random booleans
                    row[col.name] = random.choice([True, False])
                elif col.data_type.value == 'DATE':
                    # Generate random dates
                    start_date = datetime(2020, 1, 1)
                    end_date = datetime(2024, 12, 31)
                    random_date = start_date + timedelta(days=random.randint(0, (end_date - start_date).days))
                    row[col.name] = random_date.strftime('%Y-%m-%d')
                elif col.data_type.value == 'TIMESTAMP':
                    # Generate random timestamps
                    start_date = datetime(2020, 1, 1)
                    end_date = datetime(2024, 12, 31)
                    random_timestamp = start_date + timedelta(
                        days=random.randint(0, (end_date - start_date).days),
                        hours=random.randint(0, 23),
                        minutes=random.randint(0, 59)
                    )
                    row[col.name] = random_timestamp.strftime('%Y-%m-%d %H:%M:%S')
                else:
                    # Default fallback
                    row[col.name] = f"Fallback_{i+1}"
            
            fallback_data.append(row)
        
        return fallback_data

    def _validate_and_fix_data(self, df: pd.DataFrame, table: Any) -> pd.DataFrame:
        """Validate and fix generated data to match schema constraints"""
        try:
            # Ensure all required columns exist
            for col in table.columns:
                if col.name not in df.columns:
                    # Add missing column with default value
                    if col.data_type.value == 'VARCHAR':
                        df[col.name] = f"Default_{col.name}"
                    elif col.data_type.value == 'INTEGER':
                        df[col.name] = 0
                    elif col.data_type.value == 'DECIMAL':
                        df[col.name] = 0.0
                    elif col.data_type.value == 'BOOLEAN':
                        df[col.name] = False
                    elif col.data_type.value == 'DATE':
                        df[col.name] = datetime.now().strftime('%Y-%m-%d')
                    elif col.data_type.value == 'TIMESTAMP':
                        df[col.name] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    else:
                        df[col.name] = f"Default_{col.name}"
            
            # Fix data types
            for col in table.columns:
                if col.name in df.columns:
                    try:
                        if col.data_type.value == 'INTEGER':
                            df[col.name] = pd.to_numeric(df[col.name], errors='coerce').fillna(0).astype(int)
                        elif col.data_type.value == 'DECIMAL':
                            df[col.name] = pd.to_numeric(df[col.name], errors='coerce').fillna(0.0)
                        elif col.data_type.value == 'BOOLEAN':
                            df[col.name] = df[col.name].astype(bool)
                        elif col.data_type.value == 'DATE':
                            df[col.name] = pd.to_datetime(df[col.name], errors='coerce').dt.strftime('%Y-%m-%d')
                        elif col.data_type.value == 'TIMESTAMP':
                            df[col.name] = pd.to_datetime(df[col.name], errors='coerce').dt.strftime('%Y-%m-%d %H:%M:%S')
                    except Exception as e:
                        logger.warning(f"Could not fix data type for column {col.name}: {e}")
            
            # Handle NULL constraints
            for col in table.columns:
                if not col.nullable and col.name in df.columns:
                    # Replace NULL values with defaults
                    if col.data_type.value == 'VARCHAR':
                        df[col.name] = df[col.name].fillna(f"Default_{col.name}")
                    elif col.data_type.value == 'INTEGER':
                        df[col.name] = df[col.name].fillna(0)
                    elif col.data_type.value == 'DECIMAL':
                        df[col.name] = df[col.name].fillna(0.0)
                    elif col.data_type.value == 'BOOLEAN':
                        df[col.name] = df[col.name].fillna(False)
                    elif col.data_type.value == 'DATE':
                        df[col.name] = df[col.name].fillna(datetime.now().strftime('%Y-%m-%d'))
                    elif col.data_type.value == 'TIMESTAMP':
                        df[col.name] = df[col.name].fillna(datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
            
            return df
            
        except Exception as e:
            logger.error(f"Error validating data for table {table.name}: {e}")
            return df
    
    def modify_data(self, table_name: str, current_data: pd.DataFrame, 
                   modification_prompt: str, temperature: float = 0.7) -> pd.DataFrame:
        """
        Modify existing data using natural language instructions.
        
        Allows users to iteratively refine generated data by providing textual
        feedback. The AI understands the current data context and applies the
        requested modifications while maintaining data consistency.
        
        Args:
            table_name: Name of the table being modified
            current_data: Current DataFrame with existing data
            modification_prompt: Natural language modification instructions, e.g.:
                                - "Make all email addresses end with @company.com"
                                - "Increase all prices by 10%"
                                - "Change all dates to be within 2024"
                                - "Add more diversity to the names"
            temperature: AI generation temperature (0.0-1.0)
                        Lower values = more conservative modifications
        
        Returns:
            Modified DataFrame with same structure as input. Returns original
            DataFrame if modification fails.
        
        Modification Process:
            1. Convert current data to JSON
            2. Send to AI with modification instructions
            3. Parse modified data response
            4. Validate structure matches original
            5. Return modified DataFrame
        
        Capabilities:
            - Bulk field updates (change patterns, formats)
            - Value transformations (calculations, formatting)
            - Selective modifications (conditional changes)
            - Addition/removal of rows (if explicitly requested)
        
        Limitations:
            - Cannot change column structure
            - May lose data if AI response is invalid
            - Large datasets may hit token limits
        
        Example:
            >>> modified = generator.modify_data(
            ...     table_name="users",
            ...     current_data=users_df,
            ...     modification_prompt="Make all emails use gmail.com domain"
            ... )
        """
        try:
            # Convert current data to JSON for the prompt
            current_data_json = current_data.to_json(orient='records', indent=2)
            
            prompt = f"""
You are a data modification expert. Modify the following data based on the instructions.

Table: {table_name}
Current Data (JSON format):
{current_data_json}

Modification Instructions: {modification_prompt}

Requirements:
1. Apply the modifications to the existing data
2. Maintain data consistency and types
3. Keep the same number of rows unless specifically asked to add/remove
4. Return ONLY valid JSON array format
5. Each object should represent one row

Return the modified data as JSON array:
"""
            
            response = self.model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=temperature,
                    max_output_tokens=8192,
                    response_mime_type="application/json"
                )
            )
            
            if response.text:
                try:
                    cleaned_text = self._clean_json_response(response.text)
                    modified_data = json.loads(cleaned_text)
                    return pd.DataFrame(modified_data)
                except Exception as e:
                    logger.error(f"Error parsing modified data: {e}")
                    return current_data
            else:
                logger.error("Empty response from Gemini for data modification")
                return current_data
                
        except Exception as e:
            logger.error(f"Error modifying data for table {table_name}: {e}")
            return current_data