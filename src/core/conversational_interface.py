"""
Conversational interface module for natural language data querying.

This module provides an interactive chat interface that allows users to query
their data using natural language. It integrates AI-powered SQL generation,
security guardrails, and automatic data visualization.

The interface maintains conversation history, handles multi-turn conversations,
and provides context-aware responses with SQL queries, results, and visualizations.

Key Features:
    - Natural language to SQL conversion using AI
    - Security guardrails for query validation
    - Automatic data visualization generation
    - Conversation history and context management
    - Real-time query insights and explanations
    
Example:
    ```python
    from database.database import DatabaseManager
    
    db_manager = DatabaseManager()
    interface = ConversationalInterface(db_manager)
    interface.render()  # Renders the Streamlit UI
    ```
"""

import streamlit as st
import pandas as pd
import time
from typing import Dict, List, Any, Optional, Tuple
import logging
from datetime import datetime
import json

from database.database import DatabaseManager
from generators.sql_generator import SQLGenerator
from generators.data_visualizer import DataVisualizer
from security.guardrails import GuardrailManager, ThreatLevel
from core.exceptions import handle_exception

logger = logging.getLogger(__name__)

class ConversationalInterface:
    """
    Enhanced conversational interface with streaming responses and security guardrails.
    
    This class manages the interactive chat interface for querying data using
    natural language. It coordinates between SQL generation, query execution,
    security validation, and result visualization.
    
    Attributes:
        db_manager: DatabaseManager instance for database operations
        sql_generator: SQLGenerator instance for natural language to SQL conversion
        visualizer: DataVisualizer instance for creating charts and graphs
        guardrail_manager: GuardrailManager instance for security validation
    
    Session State Variables:
        conversation_history: List of conversation messages (user and assistant)
        current_dataset: Currently selected dataset information
    """
    
    def __init__(self, db_manager: DatabaseManager):
        """
        Initialize the conversational interface with required components.
        
        Args:
            db_manager: DatabaseManager instance for executing queries and
                       accessing database metadata
        
        Initializes:
            - SQL generator for natural language query conversion
            - Data visualizer for automatic chart generation
            - Security guardrail manager for query validation
            - Session state for conversation history and dataset tracking
        """
        self.db_manager = db_manager
        self.sql_generator = SQLGenerator()
        self.visualizer = DataVisualizer()
        self.guardrail_manager = GuardrailManager()
        
        # Initialize session state for conversation history
        if 'conversation_history' not in st.session_state:
            st.session_state.conversation_history = []
        
        if 'current_dataset' not in st.session_state:
            st.session_state.current_dataset = None
    
    def render(self):
        """
        Render the complete conversational interface UI.
        
        Displays the main chat interface including:
            - Dataset selection dropdown
            - Conversation history with messages
            - Query input area
            - SQL query display
            - Query results and visualizations
            - Sidebar with additional features
        
        The interface is only fully rendered when a dataset is selected.
        Otherwise, displays a message to select or create a dataset first.
        """
        st.header("💬 Chat with Your Data")
        
        # Dataset selection
        self._render_dataset_selection()
        
        if st.session_state.current_dataset:
            # Main chat interface
            self._render_chat_interface()
            
            # Sidebar with additional features
            self._render_sidebar()
    
    def _render_dataset_selection(self):
        """
        Render the dataset selection section.
        
        Displays:
            - Available datasets dropdown
            - Dataset description and metadata
            - Connected tables count and names
        
        Updates session state with the selected dataset information including
        dataset ID, name, and description. Also validates that the selected
        dataset contains queryable tables.
        """
        st.subheader("1. Select Dataset")
        
        # Get available datasets
        datasets = self.db_manager.get_datasets()
        
        if not datasets:
            st.info("No datasets available. Please generate some data first in the Data Generation tab.")
            return
        
        # Dataset selection
        dataset_options = {f"{d['name']} ({str(d['created_at'])[:10]})": d['id'] for d in datasets}
        selected_dataset = st.selectbox("Choose a dataset:", list(dataset_options.keys()))
        
        if selected_dataset:
            dataset_id = dataset_options[selected_dataset]
            dataset_info = next(d for d in datasets if d['id'] == dataset_id)
            
            # Store current dataset
            st.session_state.current_dataset = {
                'id': dataset_id,
                'name': dataset_info['name'],
                'description': dataset_info.get('description', 'No description')
            }
            
            # Show dataset info
            st.info(f"**Description:** {dataset_info.get('description', 'No description')}")
            
            # Get available tables for this dataset
            tables = self.db_manager.get_all_tables()
            if tables:
                st.success(f"✅ Connected to dataset with {len(tables)} tables: {', '.join(tables)}")
            else:
                st.warning("⚠️ No tables found in the selected dataset")
    
    def _render_chat_interface(self):
        """Render main chat interface"""
        st.subheader("2. Ask Questions About Your Data")
        
        # Chat history
        self._render_chat_history()
        
        # Input area
        self._render_input_area()
    
    def _render_chat_history(self):
        """Render conversation history"""
        if st.session_state.conversation_history:
            st.subheader("💬 Conversation History")
            
            for i, message in enumerate(st.session_state.conversation_history):
                with st.container():
                    if message['type'] == 'user':
                        st.markdown(f"**👤 You:** {message['content']}")
                    else:
                        st.markdown(f"**🤖 Assistant:** {message['content']}")
                        
                        # Show SQL query if available
                        if 'sql' in message:
                            with st.expander("🔍 View SQL Query", expanded=False):
                                st.code(message['sql'], language='sql')
                        
                        # Show results if available
                        if 'results' in message and message['results'] is not None:
                            with st.expander("📊 View Results", expanded=False):
                                st.dataframe(message['results'], use_container_width=True)
                        
                        # Show visualization if available
                        if 'visualization' in message and message['visualization']:
                            with st.expander("📈 View Visualization", expanded=False):
                                st.plotly_chart(message['visualization'], use_container_width=True)
                        
                        # Show security warnings if any
                        if 'security_warnings' in message and message['security_warnings']:
                            for warning in message['security_warnings']:
                                st.warning(f"⚠️ {warning}")
                    
                    st.markdown("---")
    
    def _render_input_area(self):
        """Render input area for new questions"""
        # Text input for new question
        user_input = st.text_area(
            "Ask a question about your data:",
            placeholder="e.g., 'Show me the top 10 customers by total spent' or 'What is the average order value by month?'",
            height=100,
            key="user_input"
        )
        
        # Submit button
        col1, col2, col3 = st.columns([1, 1, 4])
        
        with col1:
            if st.button("🔍 Ask Question", type="primary"):
                if user_input.strip():
                    with st.spinner("🤖 Assistant is thinking..."):
                        self._process_user_query(user_input.strip())
                else:
                    st.warning("Please enter a question.")
        
        with col2:
            if st.button("🗑️ Clear History"):
                st.session_state.conversation_history = []
                st.rerun()
    
    def _render_sidebar(self):
        """Render sidebar with additional features"""
        with st.sidebar:
            st.subheader("🔧 Additional Features")
            
            
            # Security status
            st.subheader("🛡️ Security Status")
            if st.session_state.conversation_history:
                recent_threats = []
                for message in st.session_state.conversation_history[-5:]:
                    if 'security_warnings' in message:
                        recent_threats.extend(message['security_warnings'])
                
                if recent_threats:
                    st.warning(f"⚠️ {len(recent_threats)} recent security warnings")
                else:
                    st.success("✅ No recent security issues")
            
            # Dataset info
            st.subheader("📊 Dataset Info")
            if st.session_state.current_dataset:
                st.info(f"**Current Dataset:** {st.session_state.current_dataset['name']}")
                
                tables = self.db_manager.get_all_tables()
                if tables:
                    st.write(f"**Tables:** {len(tables)}")
                    for table in tables[:5]:  # Show first 5 tables
                        st.write(f"• {table}")
                    if len(tables) > 5:
                        st.write(f"... and {len(tables) - 5} more")
    
    def _process_user_query(self, query: str):
        """
        Process user query through complete pipeline with security validation.
        
        Pipeline stages:
            1. Security analysis using guardrails
            2. Query sanitization if needed
            3. Natural language to SQL conversion
            4. SQL query validation
            5. Query execution
            6. Result visualization generation
            7. Insight generation
            8. Response formatting and display
        
        Args:
            query: User's natural language query string
        
        Security:
            Queries are analyzed for prompt injection, topic adherence, and PII.
            Dangerous queries are blocked and sanitized queries may be used.
            All security events are logged for monitoring.
        
        Side Effects:
            - Adds user message to conversation history
            - Adds assistant response to conversation history
            - Triggers Streamlit rerun to update UI
            - Logs security events for suspicious/dangerous queries
        
        Error Handling:
            All exceptions are caught, logged, and converted to user-friendly
            error messages using the handle_exception function.
        """
        try:
            # Add user message to history
            st.session_state.conversation_history.append({
                'type': 'user',
                'content': query,
                'timestamp': datetime.now().isoformat()
            })
            
            # Analyze query with guardrails
            guardrail_result = self.guardrail_manager.analyze_query(query)
            
            # Log security event if needed
            if guardrail_result.threat_level != ThreatLevel.SAFE:
                self.guardrail_manager.log_security_event(query, guardrail_result)
            
            # Check if query should be blocked
            if guardrail_result.threat_level == ThreatLevel.BLOCKED:
                self._add_assistant_message(
                    "I cannot process this request due to security concerns. Please rephrase your question to focus on data analysis only.",
                    security_warnings=guardrail_result.recommendations
                )
                st.rerun()
                return
            
            # Use sanitized query if needed
            if guardrail_result.sanitized_query != query:
                query = guardrail_result.sanitized_query
                st.warning("⚠️ Query was sanitized for security reasons")
            
            # Generate SQL query
            with st.spinner("🤖 Generating SQL query..."):
                tables = self.db_manager.get_all_tables()
                table_schemas = self.db_manager.get_all_table_schemas()
                sql_query, explanation = self.sql_generator.generate_sql(query, tables, table_schemas)
            
            if not sql_query:
                self._add_assistant_message(
                    "I couldn't generate a SQL query for your question. Please try rephrasing it or ask about specific data in your tables.",
                    security_warnings=guardrail_result.recommendations if guardrail_result.threat_level != ThreatLevel.SAFE else None
                )
                st.rerun()
                return
            
            # Validate SQL query
            is_valid, validation_message = self.sql_generator.validate_sql(sql_query, tables)
            if not is_valid:
                self._add_assistant_message(
                    f"I generated a SQL query, but it's not valid: {validation_message}. Please try rephrasing your question.",
                    sql=sql_query,
                    security_warnings=guardrail_result.recommendations if guardrail_result.threat_level != ThreatLevel.SAFE else None
                )
                st.rerun()
                return
            
            # Execute SQL query
            with st.spinner("📊 Executing query..."):
                results_df = self.db_manager.execute_query(sql_query)
            
            if results_df is None or results_df.empty:
                empty_message = "The query executed successfully but returned no results. This might mean there's no data matching your criteria."
                if explanation:
                    empty_message += f"\n\n**Query Explanation:** {explanation}"
                
                self._add_assistant_message(
                    empty_message,
                    sql=sql_query,
                    security_warnings=guardrail_result.recommendations if guardrail_result.threat_level != ThreatLevel.SAFE else None
                )
                st.rerun()
                return
            
            # Generate visualization
            visualization = None
            try:
                with st.spinner("📈 Creating visualization..."):
                    # Auto-detect best visualization
                    visualization = self.visualizer.create_visualization(results_df, "auto")
            except Exception as e:
                logger.warning(f"Could not create visualization: {e}")
            
            # Create response message
            response_message = f"Here are the results for your query: **{query}**\n\n"
            response_message += f"**Query Results:** {len(results_df)} rows returned\n\n"
            
            if explanation:
                response_message += f"**Explanation:** {explanation}\n\n"
            
            # Add insights
            insights = self._generate_insights(results_df, query)
            if insights:
                response_message += "**Key Insights:**\n"
                for insight in insights:
                    response_message += f"• {insight}\n"
                response_message += "\n"
            
            # Add assistant message to history
            self._add_assistant_message(
                response_message,
                sql=sql_query,
                results=results_df,
                visualization=visualization,
                security_warnings=guardrail_result.recommendations if guardrail_result.threat_level != ThreatLevel.SAFE else None
            )
            
            st.rerun()
            
        except Exception as e:
            logger.error(f"Error processing user query: {e}")
            # Use user-friendly error message
            error_message = handle_exception(e)
            self._add_assistant_message(
                error_message,
                security_warnings=guardrail_result.recommendations if 'guardrail_result' in locals() and guardrail_result.threat_level != ThreatLevel.SAFE else None
            )
            st.rerun()
    
    def _add_assistant_message(self, content: str, sql: str = None, results: pd.DataFrame = None, 
                              visualization = None, security_warnings: List[str] = None):
        """Add assistant message to conversation history"""
        message = {
            'type': 'assistant',
            'content': content,
            'timestamp': datetime.now().isoformat()
        }
        
        if sql:
            message['sql'] = sql
        if results is not None:
            message['results'] = results
        if visualization:
            message['visualization'] = visualization
        if security_warnings:
            message['security_warnings'] = security_warnings
        
        st.session_state.conversation_history.append(message)
    
    def _generate_insights(self, df: pd.DataFrame, query: str) -> List[str]:
        """
        Generate automatic insights from query results.
        
        Analyzes the result DataFrame to provide contextual insights including:
            - Row count summary
            - Statistical summaries for numeric columns (mean, min, max)
            - Cardinality and mode for categorical columns
            - Query-specific insights based on query keywords
        
        Args:
            df: Result DataFrame from executed query
            query: Original user query string for context
        
        Returns:
            List of insight strings (limited to 5 insights)
        
        Insights Generated:
            - Basic: Row counts and column statistics
            - Numeric: Averages, ranges for up to 3 numeric columns
            - Categorical: Unique values, most common values for up to 2 columns
            - Query-specific: Contextual insights based on query type
        
        Example:
            >>> df = pd.DataFrame({'sales': [100, 200, 150], 'region': ['A', 'B', 'A']})
            >>> insights = self._generate_insights(df, "total sales by region")
            >>> print(insights)
            ['Query returned 3 rows', 'sales: average 150.00, range 100.00 to 200.00', ...]
        """
        insights = []
        
        try:
            # Basic insights
            if len(df) > 0:
                insights.append(f"Query returned {len(df)} rows")
            
            # Numeric column insights
            numeric_cols = df.select_dtypes(include=['number']).columns
            if len(numeric_cols) > 0:
                for col in numeric_cols[:3]:  # Limit to first 3 numeric columns
                    if df[col].dtype in ['int64', 'float64']:
                        mean_val = df[col].mean()
                        max_val = df[col].max()
                        min_val = df[col].min()
                        insights.append(f"{col}: average {mean_val:.2f}, range {min_val:.2f} to {max_val:.2f}")
            
            # Categorical column insights
            categorical_cols = df.select_dtypes(include=['object', 'category']).columns
            if len(categorical_cols) > 0:
                for col in categorical_cols[:2]:  # Limit to first 2 categorical columns
                    unique_count = df[col].nunique()
                    most_common = df[col].mode().iloc[0] if not df[col].mode().empty else "N/A"
                    insights.append(f"{col}: {unique_count} unique values, most common: {most_common}")
            
            # Query-specific insights
            query_lower = query.lower()
            if 'top' in query_lower or 'highest' in query_lower:
                insights.append("Results are ordered by the specified criteria")
            elif 'average' in query_lower or 'mean' in query_lower:
                insights.append("Results show average values")
            elif 'count' in query_lower or 'number' in query_lower:
                insights.append("Results show counts/frequencies")
            
        except Exception as e:
            logger.warning(f"Could not generate insights: {e}")
        
        return insights[:5]  # Limit to 5 insights
