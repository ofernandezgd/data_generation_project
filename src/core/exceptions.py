"""Custom exceptions with user-friendly error messages"""


class SyntheticDataException(Exception):
    """Base exception for synthetic data generation application"""
    
    def __init__(self, message: str, user_message: str = None, details: dict = None):
        """
        Initialize exception
        
        Args:
            message: Technical error message for logging
            user_message: User-friendly message to display
            details: Additional error details
        """
        super().__init__(message)
        self.message = message
        self.user_message = user_message or message
        self.details = details or {}
    
    def get_user_message(self) -> str:
        """Get user-friendly error message"""
        return self.user_message


class ConfigurationError(SyntheticDataException):
    """Configuration or environment variable errors"""
    
    def __init__(self, message: str, missing_var: str = None):
        user_message = (
            f"⚙️ Configuration Error: {message}\n\n"
            "Please check your environment variables in the .env file.\n"
        )
        if missing_var:
            user_message += f"Missing required variable: {missing_var}\n"
            user_message += f"Add '{missing_var}=your_value_here' to your .env file."
        
        super().__init__(
            message=message,
            user_message=user_message,
            details={"missing_var": missing_var} if missing_var else {}
        )


class DatabaseConnectionError(SyntheticDataException):
    """Database connection errors"""
    
    def __init__(self, message: str, db_url: str = None):
        user_message = (
            f"🗄️ Database Connection Error\n\n"
            "Unable to connect to the database. Please check:\n"
            "• Is PostgreSQL running?\n"
            "• Is the database URL correct in your .env file?\n"
            "• Can you access the database from this machine?\n\n"
            f"Technical details: {message}"
        )
        
        super().__init__(
            message=message,
            user_message=user_message,
            details={"db_url": db_url} if db_url else {}
        )


class APIError(SyntheticDataException):
    """API-related errors (Gemini, etc.)"""
    
    def __init__(self, message: str, api_name: str = "API", status_code: int = None):
        user_message = (
            f"🌐 {api_name} Error\n\n"
            f"We encountered an issue communicating with {api_name}.\n\n"
        )
        
        if status_code == 429:
            user_message += (
                "⚠️ Rate Limit Exceeded\n"
                "You've made too many requests. Please wait a moment and try again."
            )
        elif status_code == 401:
            user_message += (
                "🔑 Authentication Failed\n"
                "Your API key appears to be invalid. Please check your .env file."
            )
        elif status_code == 503:
            user_message += (
                "⏰ Service Temporarily Unavailable\n"
                "The API service is temporarily unavailable. Please try again in a few minutes."
            )
        else:
            user_message += f"Technical details: {message}"
        
        super().__init__(
            message=message,
            user_message=user_message,
            details={"api_name": api_name, "status_code": status_code}
        )


class DataGenerationError(SyntheticDataException):
    """Data generation errors"""
    
    def __init__(self, message: str, table_name: str = None, suggestion: str = None):
        user_message = (
            f"📊 Data Generation Error\n\n"
            "We encountered an issue generating your synthetic data.\n\n"
        )
        
        if table_name:
            user_message += f"Table: {table_name}\n"
        
        if suggestion:
            user_message += f"\n💡 Suggestion: {suggestion}\n"
        else:
            user_message += (
                "\n💡 Suggestions:\n"
                "• Check your DDL schema for syntax errors\n"
                "• Try reducing the number of rows to generate\n"
                "• Simplify your custom generation instructions\n"
            )
        
        user_message += f"\nTechnical details: {message}"
        
        super().__init__(
            message=message,
            user_message=user_message,
            details={"table_name": table_name}
        )


class DDLParseError(SyntheticDataException):
    """DDL parsing errors"""
    
    def __init__(self, message: str, ddl_snippet: str = None):
        user_message = (
            f"📝 DDL Schema Error\n\n"
            "We couldn't parse your database schema.\n\n"
            "💡 Common issues:\n"
            "• Missing semicolons (;) at the end of statements\n"
            "• Unsupported SQL syntax or data types\n"
            "• Typos in CREATE TABLE statements\n"
            "• Missing column definitions\n\n"
        )
        
        if ddl_snippet:
            user_message += f"Problem near: {ddl_snippet[:100]}...\n\n"
        
        user_message += f"Technical details: {message}"
        
        super().__init__(
            message=message,
            user_message=user_message,
            details={"ddl_snippet": ddl_snippet}
        )


class QueryExecutionError(SyntheticDataException):
    """SQL query execution errors"""
    
    def __init__(self, message: str, query: str = None):
        user_message = (
            f"🔍 Query Execution Error\n\n"
            "We couldn't execute your query.\n\n"
            "💡 Suggestions:\n"
            "• Try rephrasing your question\n"
            "• Use simpler queries\n"
            "• Check that the tables and columns exist\n"
            "• Avoid complex nested queries\n\n"
        )
        
        if query:
            user_message += f"Query attempted:\n```sql\n{query[:200]}...\n```\n\n"
        
        user_message += f"Technical details: {message}"
        
        super().__init__(
            message=message,
            user_message=user_message,
            details={"query": query}
        )


class SecurityError(SyntheticDataException):
    """Security-related errors"""
    
    def __init__(self, message: str, threat_type: str = None):
        user_message = (
            f"🛡️ Security Alert\n\n"
            "Your request was blocked for security reasons.\n\n"
        )
        
        if threat_type:
            user_message += f"Reason: {threat_type}\n\n"
        
        user_message += (
            "💡 Please:\n"
            "• Focus on data analysis questions\n"
            "• Avoid system commands or instructions\n"
            "• Use appropriate language\n"
            "• Ask questions about your data only\n"
        )
        
        super().__init__(
            message=message,
            user_message=user_message,
            details={"threat_type": threat_type}
        )


class ValidationError(SyntheticDataException):
    """Data validation errors"""
    
    def __init__(self, message: str, field: str = None, expected: str = None):
        user_message = (
            f"✅ Validation Error\n\n"
            "The data provided doesn't match the expected format.\n\n"
        )
        
        if field:
            user_message += f"Field: {field}\n"
        if expected:
            user_message += f"Expected: {expected}\n"
        
        user_message += f"\nTechnical details: {message}"
        
        super().__init__(
            message=message,
            user_message=user_message,
            details={"field": field, "expected": expected}
        )


def handle_exception(exception: Exception) -> str:
    """
    Convert any exception to a user-friendly message
    
    Args:
        exception: The exception to handle
        
    Returns:
        User-friendly error message
    """
    if isinstance(exception, SyntheticDataException):
        return exception.get_user_message()
    
    # Handle common Python exceptions
    if isinstance(exception, FileNotFoundError):
        return (
            "📁 File Not Found\n\n"
            f"The file '{exception.filename}' could not be found.\n"
            "Please check the file path and try again."
        )
    
    if isinstance(exception, PermissionError):
        return (
            "🔒 Permission Denied\n\n"
            "You don't have permission to access this resource.\n"
            "Please check file permissions or contact your administrator."
        )
    
    if isinstance(exception, ValueError):
        return (
            "⚠️ Invalid Value\n\n"
            f"{str(exception)}\n\n"
            "Please check your input and try again."
        )
    
    if isinstance(exception, KeyError):
        return (
            "🔑 Missing Required Field\n\n"
            f"Required field not found: {str(exception)}\n"
            "Please ensure all required fields are provided."
        )
    
    # Generic error message for unknown exceptions
    return (
        "❌ Unexpected Error\n\n"
        "Something went wrong. Please try again or contact support if the issue persists.\n\n"
        f"Error: {str(exception)}"
    )

