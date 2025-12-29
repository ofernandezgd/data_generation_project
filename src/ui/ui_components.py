"""
UI components module for the Streamlit-based user interface.

This module contains all UI component classes that render the interactive
elements of the application. Each class handles a specific tab or feature
area of the application with complete state management and user interaction.

Main Components:
    1. DataGenerationTab: Complete workflow for synthetic data generation
       - DDL schema upload and parsing
       - Generation parameter configuration
       - AI-powered data generation
       - Data preview and modification
       - Export and database persistence
    
    2. TalkToDataTab: Natural language query interface (legacy)
       - Dataset selection
       - Natural language query input
       - SQL generation and execution
       - Result display and export

The components follow Streamlit's reactive programming model with extensive
use of session state for maintaining application state across user interactions.

UI Design Principles:
    - Progressive disclosure (step-by-step workflows)
    - Immediate feedback (spinners, success/error messages)
    - Graceful error handling (user-friendly error messages)
    - Persistent state (session state for workflow continuation)
    - Responsive design (columns, expanders, containers)

Session State Variables Used:
    - generated_data: Dict of table_name -> DataFrame
    - generation_tables: List of parsed Table objects
    - generation_prompt: User's generation instructions
    - original_data: Backup for data modification reset
    - current_dataset_name: Name for saving dataset
    - current_dataset_description: Description for saving dataset

Example:
    ```python
    from database.database import DatabaseManager
    from parsers.ddl_parser import DDLSchemaParser
    from generators.data_generator import SyntheticDataGenerator
    from ui.ui_components import DataGenerationTab
    
    # Initialize components
    db = DatabaseManager()
    parser = DDLSchemaParser()
    generator = SyntheticDataGenerator()
    
    # Render the tab
    tab = DataGenerationTab(db, parser, generator)
    tab.render()
    ```

Error Handling:
    All user-facing errors are caught and displayed using Streamlit's
    error/warning/info functions. Technical errors are logged for debugging
    while users see friendly, actionable error messages.
"""

import streamlit as st
import pandas as pd
import zipfile
import io
import os
from typing import Dict, List, Any, Optional
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class DataGenerationTab:
    """
    Complete UI component for the synthetic data generation workflow.
    
    This class manages the entire data generation user experience including
    schema input, parameter configuration, data generation, preview, modification,
    and export. It coordinates between the DDL parser, data generator, and
    database manager.
    
    Workflow Steps:
        1. Schema Input: Upload DDL file or paste schema
        2. Schema Parsing: Validate and parse CREATE TABLE statements
        3. Parameter Configuration: Set rows, temperature, custom instructions
        4. Data Generation: AI-powered synthetic data creation
        5. Data Preview: View generated data with modification options
        6. Save & Download: Persist to database and/or export as ZIP
    
    Attributes:
        db_manager: DatabaseManager for persistence operations
        ddl_parser: DDLSchemaParser for schema parsing
        data_generator: SyntheticDataGenerator for AI data creation
    
    State Management:
        Uses Streamlit session state extensively to maintain workflow state
        across user interactions and reruns.
    """
    
    def __init__(self, db_manager, ddl_parser, data_generator):
        self.db_manager = db_manager
        self.ddl_parser = ddl_parser
        self.data_generator = data_generator
    
    def render(self):
        """
        Render the complete data generation tab UI.
        
        Displays the multi-step workflow for generating synthetic data.
        Handles both new data generation and display of previously generated
        data stored in session state.
        
        UI Flow:
            1. File upload or manual DDL input
            2. Schema parsing and validation
            3. Generation parameters (rows, temperature, prompt)
            4. Data generation with progress indication
            5. Data preview with modification capabilities
            6. Save to database and download options
        
        Session State Dependencies:
            - generated_data: Previously generated data (if any)
            - generation_tables: Parsed table schemas (if any)
            - generation_prompt: User's custom instructions (if any)
        
        Side Effects:
            - Updates session state with generated data
            - Automatically saves data to database
            - Triggers Streamlit reruns for UI updates
        """
        st.header("📊 Data Generation")
        
        # File upload section
        st.subheader("1. Upload DDL Schema")
        uploaded_file = st.file_uploader(
            "Choose a DDL file (.sql, .txt, .ddl)",
            type=['sql', 'txt', 'ddl'],
            help="Upload a file containing CREATE TABLE statements"
        )
        
        # Manual DDL input
        st.subheader("Or paste DDL schema manually:")
        manual_ddl = st.text_area(
            "DDL Schema",
            height=200,
            placeholder="CREATE TABLE users (id INTEGER PRIMARY KEY, name VARCHAR(100), email VARCHAR(255));"
        )
        
        ddl_content = None
        if uploaded_file:
            ddl_content = uploaded_file.read().decode('utf-8')
        elif manual_ddl.strip():
            ddl_content = manual_ddl
        
        if ddl_content:
            self._process_ddl_and_generate(ddl_content)
        
        # Always show generated data sections if data exists in session state
        if 'generated_data' in st.session_state and 'generation_tables' in st.session_state:
            generated_data = st.session_state['generated_data']
            tables = st.session_state['generation_tables']
            generation_prompt = st.session_state.get('generation_prompt', '')
            
            if generated_data and tables:
                # Only show this message if we're not processing DDL
                if not ddl_content:
                    st.success(f"Data available for {len(generated_data)} tables!")
                
                # Show generated data
                self._display_generated_data(generated_data, tables, "session")
                
                # Save to database and provide download options
                self._save_and_download_data(generated_data, tables, generation_prompt)
    
    def _process_ddl_and_generate(self, ddl_content: str):
        """Process DDL content and show generation options"""
        
        # Parse DDL
        with st.spinner("Parsing DDL schema..."):
            tables = self.ddl_parser.parse_ddl(ddl_content)
        
        if not tables:
            st.error("Failed to parse DDL schema. Please check your input.")
            return
        
        # Show schema summary
        st.success(f"Successfully parsed {len(tables)} tables!")
        
        with st.expander("📋 Schema Summary", expanded=False):
            schema_summary = self.ddl_parser.get_schema_summary(tables)
            st.json(schema_summary)
        
        # Generation parameters
        st.subheader("2. Generation Parameters")
        
        col1, col2 = st.columns(2)
        with col1:
            rows_per_table = st.number_input(
                "Rows per table",
                min_value=1,
                max_value=10000,
                value=1000,
                help="Number of rows to generate for each table"
            )
        
        with col2:
            temperature = st.slider(
                "Temperature",
                min_value=0.0,
                max_value=1.0,
                value=0.7,
                step=0.1,
                help="Controls randomness in generation (0.0 = deterministic, 1.0 = very random)"
            )
        
        # Additional prompt
        generation_prompt = st.text_area(
            "Additional Instructions (Optional)",
            placeholder="e.g., 'Generate realistic customer data for an e-commerce platform'",
            help="Provide additional context or requirements for data generation"
        )
        
        # Generate button
        if st.button("🚀 Generate Data", type="primary"):
            with st.spinner("Generating synthetic data... This may take a few minutes."):
                self._generate_data(tables, generation_prompt, temperature, rows_per_table)
    
    def _generate_data(self, tables: List[Any], generation_prompt: str, 
                      temperature: float, rows_per_table: int):
        """Generate synthetic data"""
        
        generated_data = self.data_generator.generate_data(
            tables, generation_prompt, temperature, rows_per_table
        )
        
        if not generated_data:
            st.error("Failed to generate data. Please check your configuration and try again.")
            return
        
        st.success(f"Successfully generated data for {len(generated_data)} tables!")
        
        # Store generated data in session state
        st.session_state['generated_data'] = generated_data
        st.session_state['generation_tables'] = tables
        st.session_state['generation_prompt'] = generation_prompt
        
        # Automatically save to database
        self._auto_save_to_database(generated_data, tables, generation_prompt)
    
    def _display_generated_data(self, generated_data: Dict[str, pd.DataFrame], tables: List[Any], key_prefix: str = "main"):
        """Display generated data with modification options"""
        
        st.subheader("3. Generated Data Preview")
        
        # Create tabs for each table
        table_names = list(generated_data.keys())
        if len(table_names) > 1:
            selected_table = st.selectbox("Select table to view:", table_names, key=f"table_selector_{key_prefix}")
        else:
            selected_table = table_names[0]
        
        if selected_table in generated_data:
            df = generated_data[selected_table]
            
            # Show data preview
            st.write(f"**Table: {selected_table}** ({len(df)} rows)")
            st.dataframe(df.head(10), use_container_width=True)
            
            # Data modification section
            st.subheader("4. Modify Data")
            st.write("You can modify the generated data by providing textual feedback:")
            
            modification_feedback = st.text_area(
                f"Modification instructions for {selected_table}:",
                placeholder="e.g., 'Make all email addresses end with @company.com' or 'Increase all prices by 10%'",
                key=f"modify_{selected_table}_{key_prefix}"
            )
            
            col1, col2 = st.columns([1, 4])
            with col1:
                if st.button(f"Apply Changes", key=f"apply_{selected_table}_{key_prefix}"):
                    if modification_feedback.strip():
                        with st.spinner(f"Modifying data for {selected_table}..."):
                            self._modify_table_data(selected_table, df, modification_feedback)
                    else:
                        st.warning("Please provide modification instructions.")
            
            with col2:
                if st.button(f"Reset to Original", key=f"reset_{selected_table}_{key_prefix}"):
                    # Reset to original generated data
                    if 'original_data' in st.session_state:
                        st.session_state['generated_data'][selected_table] = st.session_state['original_data'][selected_table]
                        st.rerun()
    
    def _modify_table_data(self, table_name: str, current_data: pd.DataFrame, feedback: str):
        """
        Modify table data based on natural language feedback.
        
        Uses AI to apply user-requested modifications to generated data,
        enabling iterative refinement of the dataset.
        
        Args:
            table_name: Name of the table being modified
            current_data: Current DataFrame to modify
            feedback: Natural language modification instructions from user
        
        Process:
            1. Backup original data (if first modification)
            2. Call AI data generator with modification prompt
            3. Update session state with modified data
            4. Trigger UI rerun to show changes
        
        Backup Strategy:
            The first modification backs up the original data in session state,
            allowing users to reset changes if needed.
        
        Error Handling:
            Displays user-friendly error messages if modification fails.
            Original data is preserved on failure.
        
        Example Modifications:
            - "Change all emails to use @company.com domain"
            - "Increase all prices by 10%"
            - "Make dates more recent (within last year)"
        """
        
        # Store original data if not already stored
        if 'original_data' not in st.session_state:
            st.session_state['original_data'] = st.session_state['generated_data'].copy()
        
        modified_data = self.data_generator.modify_data(
            table_name, current_data, feedback
        )
        
        if modified_data is not None:
            st.session_state['generated_data'][table_name] = modified_data
            st.success(f"Successfully modified data for {table_name}!")
            st.rerun()
        else:
            st.error("Failed to modify data. Please check your instructions and try again.")
    
    def _save_and_download_data(self, generated_data: Dict[str, pd.DataFrame], 
                               tables: List[Any], generation_prompt: str):
        """Save data to database and provide download options"""
        
        st.subheader("5. Save & Download")
        
        # Initialize session state for dataset name and description
        if 'current_dataset_name' not in st.session_state:
            st.session_state.current_dataset_name = f"Synthetic_Data_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        if 'current_dataset_description' not in st.session_state:
            st.session_state.current_dataset_description = ""
        
        # Dataset name and description inputs
        dataset_name = st.text_input(
            "Dataset Name",
            value=st.session_state.current_dataset_name,
            help="Name for this dataset",
            key="dataset_name_input"
        )
        
        dataset_description = st.text_area(
            "Description (Optional)",
            value=st.session_state.current_dataset_description,
            placeholder="Brief description of this dataset",
            key="dataset_description_input"
        )
        
        # Update session state when values change
        st.session_state.current_dataset_name = dataset_name
        st.session_state.current_dataset_description = dataset_description
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("💾 Save to Database", key="save_to_db_btn"):
                if dataset_name.strip():
                    self._save_to_database(generated_data, tables, dataset_name.strip(), 
                                         dataset_description.strip(), generation_prompt)
                else:
                    st.error("❌ Please provide a dataset name")
        
        with col2:
            if st.button("📥 Download Data", key="download_data_btn"):
                if dataset_name.strip():
                    self._download_data(generated_data, dataset_name.strip())
                else:
                    st.error("❌ Please provide a dataset name")
    
    def _auto_save_to_database(self, generated_data: Dict[str, pd.DataFrame], 
                              tables: List[Any], generation_prompt: str):
        """Automatically save generated data to database"""
        
        try:
            # Generate dataset name
            dataset_name = f"Synthetic_Data_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            description = f"Auto-generated dataset with {len(generated_data)} tables"
            
            # Create DDL string from tables
            ddl_string = self._create_ddl_string(tables)
            
            # Save dataset metadata
            dataset_id = self.db_manager.save_dataset_metadata(
                dataset_name, description, ddl_string, generation_prompt
            )
            
            # Execute DDL to create tables
            if self.db_manager.execute_ddl(ddl_string):
                # Insert data into tables
                success_count = 0
                for table_name, df in generated_data.items():
                    if self.db_manager.insert_dataframe(table_name, df):
                        success_count += 1
                
                if success_count == len(generated_data):
                    st.success(f"✅ Data automatically saved to database as '{dataset_name}'")
                    st.info("💡 You can now use 'Chat with Your Data' to query this dataset!")
                else:
                    st.warning(f"⚠️ Only {success_count}/{len(generated_data)} tables saved successfully")
            else:
                st.error("❌ Failed to create database tables")
                
        except Exception as e:
            st.error(f"❌ Error auto-saving to database: {e}")
            logger.error(f"Auto-save error: {e}")

    def _save_to_database(self, generated_data: Dict[str, pd.DataFrame], 
                         tables: List[Any], dataset_name: str, 
                         description: str, generation_prompt: str):
        """Save generated data to database"""
        
        try:
            # Create DDL string from tables
            ddl_string = self._create_ddl_string(tables)
            
            # Save dataset metadata
            dataset_id = self.db_manager.save_dataset_metadata(
                dataset_name, description, ddl_string, generation_prompt
            )
            
            # Execute DDL to create tables
            if self.db_manager.execute_ddl(ddl_string):
                # Insert data into tables
                for table_name, df in generated_data.items():
                    if self.db_manager.insert_dataframe(table_name, df):
                        st.success(f"✅ Saved {table_name} to database")
                    else:
                        st.error(f"❌ Failed to save {table_name}")
                
                st.success(f"✅ Dataset '{dataset_name}' saved successfully!")
            else:
                st.error("❌ Failed to create database tables")
                
        except Exception as e:
            st.error(f"❌ Error saving to database: {e}")
            logger.error(f"Database save error: {e}")
    
    def _download_data(self, generated_data: Dict[str, pd.DataFrame], dataset_name: str):
        """
        Create downloadable ZIP archive of generated data.
        
        Packages all generated tables as CSV files plus metadata into a
        single ZIP archive for download.
        
        Args:
            generated_data: Dictionary mapping table names to DataFrames
            dataset_name: Name to use for the ZIP file
        
        ZIP Contents:
            - {table_name}.csv: One CSV file per table
            - metadata.json: Dataset metadata including:
                * dataset_name
                * generated_at (ISO timestamp)
                * tables (list of table names)
                * total_rows (sum across all tables)
        
        Process:
            1. Create in-memory ZIP archive
            2. Add CSV for each table
            3. Add metadata JSON file
            4. Provide Streamlit download button
        
        Memory Efficiency:
            Uses io.BytesIO to create ZIP in memory without temporary files.
        
        Error Handling:
            Errors are caught, logged, and displayed to user with friendly
            error messages.
        
        Example:
            Download creates: "MyDataset_20240115.zip" containing:
                - users.csv
                - orders.csv
                - metadata.json
        """
        
        try:
            # Create ZIP file in memory
            zip_buffer = io.BytesIO()
            
            with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                # Add CSV files for each table
                for table_name, df in generated_data.items():
                    csv_buffer = io.StringIO()
                    df.to_csv(csv_buffer, index=False)
                    zip_file.writestr(f"{table_name}.csv", csv_buffer.getvalue())
                
                # Add metadata file
                metadata = {
                    'dataset_name': dataset_name,
                    'generated_at': datetime.now().isoformat(),
                    'tables': list(generated_data.keys()),
                    'total_rows': sum(len(df) for df in generated_data.values())
                }
                import json
                zip_file.writestr("metadata.json", json.dumps(metadata, indent=2))
            
            zip_buffer.seek(0)
            
            # Provide download button
            st.download_button(
                label="📥 Download ZIP Archive",
                data=zip_buffer.getvalue(),
                file_name=f"{dataset_name}.zip",
                mime="application/zip"
            )
            
        except Exception as e:
            st.error(f"❌ Error creating download: {e}")
            logger.error(f"Download creation error: {e}")
    
    def _create_ddl_string(self, tables: List[Any]) -> str:
        """Create DDL string from parsed tables"""
        ddl_statements = []
        
        for table in tables:
            # Create CREATE TABLE statement
            columns = []
            for col in table.columns:
                col_def = f"{col.name} {col.data_type.value}"
                if col.length:
                    col_def += f"({col.length})"
                elif col.precision and col.scale:
                    col_def += f"({col.precision},{col.scale})"
                
                if not col.nullable:
                    col_def += " NOT NULL"
                
                if col.default_value:
                    col_def += f" DEFAULT {col.default_value}"
                
                columns.append(col_def)
            
            # Add constraints
            if table.primary_keys:
                pk_cols = ", ".join(table.primary_keys)
                columns.append(f"PRIMARY KEY ({pk_cols})")
            
            for fk_col, fk_table, fk_column in table.foreign_keys:
                columns.append(f"FOREIGN KEY ({fk_col}) REFERENCES {fk_table}({fk_column})")
            
            create_stmt = f"CREATE TABLE {table.name} (\n  " + ",\n  ".join(columns) + "\n);"
            ddl_statements.append(create_stmt)
        
        return "\n\n".join(ddl_statements)


class TalkToDataTab:
    """
    Legacy UI component for natural language data querying.
    
    NOTE: This class is largely superseded by ConversationalInterface in
    core/conversational_interface.py which provides more advanced features.
    
    This simpler implementation provides:
        - Dataset selection from saved datasets
        - Natural language query input
        - Basic SQL generation using Gemini
        - Query execution and result display
        - CSV export of results
    
    Limitations:
        - No conversation history
        - No security guardrails
        - No automatic visualization
        - Basic error handling
        - No query validation
    
    Attributes:
        db_manager: DatabaseManager for query execution
    
    Deprecation Notice:
        Consider using ConversationalInterface for new features. This class
        is maintained for backward compatibility.
    """
    
    def __init__(self, db_manager):
        """
        Initialize the Talk to Data tab.
        
        Args:
            db_manager: DatabaseManager instance for database operations
        """
        self.db_manager = db_manager
    
    def render(self):
        """Render the Talk to your Data tab"""
        st.header("💬 Talk to your Data")
        
        # Get available datasets
        datasets = self.db_manager.get_datasets()
        
        if not datasets:
            st.info("No datasets available. Please generate some data first in the Data Generation tab.")
            return
        
        # Dataset selection
        st.subheader("1. Select Dataset")
        dataset_options = {f"{d['name']} ({d['created_at'][:10]})": d['id'] for d in datasets}
        selected_dataset = st.selectbox("Choose a dataset:", list(dataset_options.keys()))
        
        if selected_dataset:
            dataset_id = dataset_options[selected_dataset]
            
            # Show dataset info
            dataset_info = next(d for d in datasets if d['id'] == dataset_id)
            st.info(f"**Description:** {dataset_info.get('description', 'No description')}")
            
            # Natural language query interface
            st.subheader("2. Ask Questions About Your Data")
            
            query = st.text_area(
                "Enter your question:",
                placeholder="e.g., 'Show me the top 10 customers by total orders' or 'What is the average salary by department?'",
                height=100
            )
            
            if st.button("🔍 Execute Query", type="primary"):
                if query.strip():
                    self._execute_natural_language_query(query, dataset_id)
                else:
                    st.warning("Please enter a question.")
    
    def _execute_natural_language_query(self, query: str, dataset_id: int):
        """
        Execute natural language query with basic SQL generation.
        
        Converts user's natural language question to SQL using Gemini,
        executes the query, and displays results.
        
        Args:
            query: Natural language question from user
            dataset_id: ID of the selected dataset (currently unused)
        
        Process:
            1. Get available tables from database
            2. Create SQL generation prompt
            3. Call Gemini API for SQL generation
            4. Clean up generated SQL (remove markdown)
            5. Execute SQL query
            6. Display results and provide download option
        
        Limitations:
            - No security validation
            - No query caching
            - No conversation context
            - Basic error handling
        
        Example:
            User: "Show me the top 10 customers by total spent"
            → Generates: SELECT customer_id, SUM(total) ...
            → Executes and displays results
        """
        
        # Get available tables for this dataset
        tables = self.db_manager.get_all_tables()
        
        if not tables:
            st.error("No tables found in the selected dataset.")
            return
        
        # Create prompt for SQL generation
        prompt = f"""
You are a SQL expert. Convert the following natural language question into a SQL query.

Available tables: {', '.join(tables)}

Question: {query}

Requirements:
1. Generate a valid SQL query that answers the question
2. Use appropriate JOINs if data from multiple tables is needed
3. Include proper WHERE clauses for filtering
4. Use appropriate aggregation functions (COUNT, SUM, AVG, etc.) when needed
5. Order results appropriately
6. Return only the SQL query, no explanations

SQL Query:
"""
        
        try:
            # Generate SQL using Gemini
            import google.generativeai as genai
            
            genai.configure(api_key=os.getenv('GOOGLE_API_KEY'))
            model = genai.GenerativeModel('gemini-2.0-flash-exp')
            
            response = model.generate_content(prompt)
            sql_query = response.text.strip()
            
            # Remove any markdown formatting
            if sql_query.startswith('```sql'):
                sql_query = sql_query[6:]
            if sql_query.endswith('```'):
                sql_query = sql_query[:-3]
            sql_query = sql_query.strip()
            
            # Execute the query
            st.subheader("3. Query Results")
            st.code(sql_query, language='sql')
            
            with st.spinner("Executing query..."):
                result_df = self.db_manager.execute_query(sql_query)
            
            if result_df is not None and not result_df.empty:
                st.success(f"Query returned {len(result_df)} rows")
                st.dataframe(result_df, use_container_width=True)
                
                # Provide download option
                csv = result_df.to_csv(index=False)
                st.download_button(
                    label="📥 Download Results as CSV",
                    data=csv,
                    file_name=f"query_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
            else:
                st.warning("Query returned no results.")
                
        except Exception as e:
            st.error(f"Error executing query: {e}")
            logger.error(f"Query execution error: {e}")

