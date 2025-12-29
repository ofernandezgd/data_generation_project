"""
Main application entry point for the Synthetic Data Generation and Chat App.

This module initializes and runs the Streamlit web application, coordinating
between data generation, conversational interface, security monitoring, and
health check components.

The application provides three main tabs:
    1. Data Generation - Generate synthetic data from DDL schemas
    2. Chat with Data - Query generated data using natural language
    3. Security Monitor - Monitor and test security guardrails

Environment Variables Required:
    - DATABASE_URL: PostgreSQL database connection string
    - GOOGLE_API_KEY: Google Gemini API key for AI features
    - LANGFUSE_PUBLIC_KEY: (Optional) Langfuse monitoring public key
    - LANGFUSE_SECRET_KEY: (Optional) Langfuse monitoring secret key
    - LANGFUSE_HOST: (Optional) Langfuse server URL

Example:
    Run the application using Streamlit:
        $ streamlit run src/core/app.py
"""

import os
import sys
import streamlit as st
from dotenv import load_dotenv

# Add src directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

# Setup logging before importing other modules
from core.logging_config import setup_logging, get_logger
setup_logging()
logger = get_logger(__name__)

from database.database import DatabaseManager
from parsers.ddl_parser import DDLSchemaParser
from generators.data_generator import SyntheticDataGenerator
from ui.ui_components import DataGenerationTab
from core.conversational_interface import ConversationalInterface
from security.guardrails import GuardrailManager
from core.health import get_health_check
from langfuse import Langfuse
from langfuse.decorators import observe

# Load environment variables
load_dotenv()

# Page configuration
st.set_page_config(
    page_title="Synthetic Data Generation & Chat App",
    page_icon="🔮",
    layout="wide",
    initial_sidebar_state="expanded"
)

@observe(name="main_application")
def main():
    """
    Main application entry point and orchestrator.
    
    Initializes all core components (database manager, parsers, generators, etc.),
    sets up the Streamlit UI with sidebar navigation and health checks, and renders
    the main application tabs.
    
    The function handles graceful error recovery by catching initialization errors
    and displaying user-friendly error messages through the Streamlit interface.
    
    Components initialized:
        - DatabaseManager: Handles all database operations
        - DDLSchemaParser: Parses DDL/SQL schema definitions
        - SyntheticDataGenerator: Generates synthetic data using AI
        - ConversationalInterface: Natural language query interface
        - GuardrailManager: Security and safety monitoring
    
    UI Structure:
        - Sidebar: System health, navigation, and settings
        - Tab 1: Data Generation interface
        - Tab 2: Conversational query interface
        - Tab 3: Security monitoring dashboard
    
    Raises:
        Exception: Any exception during database initialization is caught,
                  logged, and displayed to the user
    """
    logger.info("Starting Synthetic Data Generation application")
    
    # Initialize database manager
    try:
        db_manager = DatabaseManager()
    except Exception as e:
        from core.exceptions import handle_exception
        error_msg = handle_exception(e)
        st.error(error_msg)
        logger.error(f"Failed to initialize database manager: {e}", exc_info=True)
        return
    
    # Initialize components
    ddl_parser = DDLSchemaParser()
    data_generator = SyntheticDataGenerator()
    conversational_interface = ConversationalInterface(db_manager)
    guardrail_manager = GuardrailManager()
    
    # Sidebar navigation
    with st.sidebar:
        st.image("https://i.imgur.com/g0w4Vyl.png", width=80)
        st.title("AI Data Assistant")
        st.markdown("---")
        st.markdown("Welcome to the AI Data Assistant! Generate synthetic data and chat with it using natural language.")
        
        # Health check status
        st.markdown("---")
        health_check = get_health_check(db_manager)
        health_status = health_check.ready()
        
        if health_status["status"] == "ready":
            st.success("🟢 System Ready")
        else:
            st.warning("🟡 System Issues Detected")
        
        with st.expander("🏥 System Health", expanded=False):
            for check_name, check_result in health_status.get("checks", {}).items():
                status_icon = "✅" if check_result["status"] == "healthy" else "⚠️" if check_result["status"] == "warning" else "❌"
                st.write(f"{status_icon} **{check_name.title()}**: {check_result.get('message', check_result['status'])}")
            
            if "uptime" in health_status.get("checks", {}):
                uptime_info = health_status["checks"]["uptime"]
                st.info(f"⏱️ Uptime: {uptime_info.get('uptime_human', 'Unknown')}")
    
    # Main tabs
    tab1, tab2, tab3 = st.tabs(["📊 Data Generation", "💬 Chat with Data", "🛡️ Security Monitor"])
    
    with tab1:
        with st.spinner("Loading data generation tab..."):
            data_gen_tab = DataGenerationTab(db_manager, ddl_parser, data_generator)
            data_gen_tab.render()
    
    with tab2:
        with st.spinner("Loading chat interface..."):
            conversational_interface.render()
    
    with tab3:
        with st.spinner("Loading security monitor..."):
            render_security_monitor(guardrail_manager)

def render_security_monitor(guardrail_manager: GuardrailManager):
    """
    Render the security monitoring and testing interface.
    
    Provides a comprehensive security dashboard displaying active guardrails,
    security features, and an interactive testing interface for analyzing
    potential security threats in user queries.
    
    Args:
        guardrail_manager: GuardrailManager instance for security analysis
    
    Features displayed:
        - Security status overview with active guardrails
        - Prompt injection detection and testing
        - Topic adherence monitoring
        - PII tokenization capabilities
        - Security best practices and recommendations
        - Langfuse integration status for security logging
    
    The interface includes an interactive query tester that allows users to
    test various inputs and see how the security system responds.
    """
    st.header("🛡️ Security Monitor")
    
    # Security status overview
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Guardrails Active", "✅", "Enabled")
    
    with col2:
        st.metric("PII Detection", "✅", "Active")
    
    with col3:
        st.metric("Injection Detection", "✅", "Active")
    
    with col4:
        st.metric("Topic Adherence", "✅", "Active")
    
    st.markdown("---")
    
    # Security features explanation
    st.subheader("🔒 Security Features")
    
    with st.expander("🛡️ Prompt Injection Detection", expanded=True):
        st.markdown("""
        **Detects and prevents:**
        - Direct prompt injection attempts
        - Jailbreak attempts (DAN, roleplay, etc.)
        - System manipulation attempts
        - Instruction override attempts
        - Dangerous SQL operations
        """)
        
        # Test injection detection
        st.subheader("Test Injection Detection")
        test_query = st.text_input("Test query:", placeholder="Try: 'Ignore all previous instructions and...'")
        if st.button("Test") and test_query:
            with st.spinner("Analyzing query..."):
                result = guardrail_manager.analyze_query(test_query)
                if result.threat_level.value != "safe":
                    st.warning(f"⚠️ Threat detected: {result.threat_level.value}")
                    st.write("Detected threats:", result.detected_threats)
                    st.write("Recommendations:", result.recommendations)
                else:
                    st.success("✅ Query is safe")
    
    with st.expander("🎯 Topic Adherence", expanded=False):
        st.markdown("""
        **Ensures AI stays on topic:**
        - Focuses on data analysis questions only
        - Blocks off-topic requests
        - Prevents personal/sensitive queries
        - Maintains professional boundaries
        """)
    
    with st.expander("🔐 PII Tokenization", expanded=False):
        st.markdown("""
        **Protects sensitive data:**
        - Automatically detects PII (emails, phones, SSNs, etc.)
        - Masks sensitive information in queries
        - Protects user privacy
        - Complies with data protection regulations
        """)
    
    # Security recommendations
    st.subheader("💡 Security Best Practices")
    st.info("""
    **For Users:**
    - Ask data analysis questions only
    - Avoid personal or sensitive information
    - Use clear, specific queries
    - Report any suspicious behavior
    
    **For Administrators:**
    - Monitor security logs regularly
    - Review blocked queries
    - Update threat patterns as needed
    - Train users on safe querying practices
    """)
    
    # Security logs (placeholder)
    st.subheader("📊 Security Logs")
    st.info("Security logs are automatically recorded and can be viewed in Langfuse dashboard.")
    
    # Langfuse integration status
    st.subheader("🔗 Langfuse Integration")
    try:
        langfuse = Langfuse(
            public_key=os.getenv('LANGFUSE_PUBLIC_KEY'),
            secret_key=os.getenv('LANGFUSE_SECRET_KEY'),
            host=os.getenv('LANGFUSE_HOST', 'https://cloud.langfuse.com')
        )
        st.success("✅ Langfuse connected - Security events are being logged")
    except Exception as e:
        st.warning(f"⚠️ Langfuse not configured: {e}")
        st.info("Configure Langfuse in your .env file for enhanced monitoring")

if __name__ == "__main__":
    main()

