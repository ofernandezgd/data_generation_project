import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from typing import  List, Any, Optional
import logging

logger = logging.getLogger(__name__)

class DataVisualizer:
    """Handles data visualization using Seaborn, Matplotlib, and Plotly"""
    
    def __init__(self):
        # Set Seaborn style
        sns.set_style("whitegrid")
        sns.set_palette("husl")
        
        # Configure matplotlib for Streamlit
        plt.rcParams['figure.figsize'] = (10, 6)
        plt.rcParams['font.size'] = 12
    
    def create_visualization(self, df: pd.DataFrame, chart_type: str, 
                           x_column: str = None, y_column: str = None, 
                           group_by: str = None, **kwargs) -> Optional[Any]:
        """Create visualization based on chart type and data"""
        try:
            if df.empty:
                st.warning("No data available for visualization")
                return None
            
            # Determine chart type based on data and user request
            if chart_type.lower() in ['bar', 'bar chart', 'barplot']:
                return self._create_bar_chart(df, x_column, y_column, group_by, **kwargs)
            elif chart_type.lower() in ['line', 'line chart', 'lineplot']:
                return self._create_line_chart(df, x_column, y_column, group_by, **kwargs)
            elif chart_type.lower() in ['scatter', 'scatter plot', 'scatterplot']:
                return self._create_scatter_plot(df, x_column, y_column, group_by, **kwargs)
            elif chart_type.lower() in ['histogram', 'hist', 'distribution']:
                return self._create_histogram(df, x_column, **kwargs)
            elif chart_type.lower() in ['pie', 'pie chart']:
                return self._create_pie_chart(df, x_column, y_column, **kwargs)
            elif chart_type.lower() in ['heatmap', 'correlation']:
                return self._create_heatmap(df, **kwargs)
            elif chart_type.lower() in ['box', 'box plot', 'boxplot']:
                return self._create_box_plot(df, x_column, y_column, **kwargs)
            elif chart_type.lower() in ['violin', 'violin plot']:
                return self._create_violin_plot(df, x_column, y_column, **kwargs)
            else:
                # Auto-detect best chart type
                return self._auto_detect_chart(df, x_column, y_column, group_by, **kwargs)
                
        except Exception as e:
            logger.error(f"Error creating visualization: {e}")
            st.error(f"Error creating visualization: {e}")
            return None
    
    def _create_bar_chart(self, df: pd.DataFrame, x_column: str, y_column: str, 
                         group_by: str = None, **kwargs) -> go.Figure:
        """Create bar chart using Plotly"""
        try:
            if not x_column or not y_column:
                # Auto-select columns
                numeric_cols = df.select_dtypes(include=['number']).columns
                categorical_cols = df.select_dtypes(include=['object', 'category']).columns
                
                if len(categorical_cols) > 0 and len(numeric_cols) > 0:
                    x_column = categorical_cols[0]
                    y_column = numeric_cols[0]
                else:
                    st.warning("Cannot create bar chart: need both categorical and numeric columns")
                    return None
            
            # Group data if needed
            if group_by and group_by in df.columns:
                grouped_df = df.groupby([x_column, group_by])[y_column].sum().reset_index()
                fig = px.bar(grouped_df, x=x_column, y=y_column, color=group_by,
                           title=f"{y_column} by {x_column} grouped by {group_by}")
            else:
                # Aggregate data
                if df[x_column].dtype == 'object':
                    aggregated_df = df.groupby(x_column)[y_column].sum().reset_index()
                else:
                    aggregated_df = df[[x_column, y_column]].copy()
                
                fig = px.bar(aggregated_df, x=x_column, y=y_column,
                           title=f"{y_column} by {x_column}")
            
            fig.update_layout(
                xaxis_title=x_column,
                yaxis_title=y_column,
                showlegend=True if group_by else False
            )
            
            return fig
            
        except Exception as e:
            logger.error(f"Error creating bar chart: {e}")
            return None
    
    def _create_line_chart(self, df: pd.DataFrame, x_column: str, y_column: str, 
                          group_by: str = None, **kwargs) -> go.Figure:
        """Create line chart using Plotly"""
        try:
            if not x_column or not y_column:
                # Auto-select columns
                numeric_cols = df.select_dtypes(include=['number']).columns
                date_cols = df.select_dtypes(include=['datetime64']).columns
                
                if len(date_cols) > 0 and len(numeric_cols) > 0:
                    x_column = date_cols[0]
                    y_column = numeric_cols[0]
                else:
                    st.warning("Cannot create line chart: need date/time and numeric columns")
                    return None
            
            # Sort by x-axis for line chart
            df_sorted = df.sort_values(x_column)
            
            if group_by and group_by in df.columns:
                fig = px.line(df_sorted, x=x_column, y=y_column, color=group_by,
                            title=f"{y_column} over {x_column} by {group_by}")
            else:
                fig = px.line(df_sorted, x=x_column, y=y_column,
                            title=f"{y_column} over {x_column}")
            
            fig.update_layout(
                xaxis_title=x_column,
                yaxis_title=y_column,
                showlegend=True if group_by else False
            )
            
            return fig
            
        except Exception as e:
            logger.error(f"Error creating line chart: {e}")
            return None
    
    def _create_scatter_plot(self, df: pd.DataFrame, x_column: str, y_column: str, 
                           group_by: str = None, **kwargs) -> go.Figure:
        """Create scatter plot using Plotly"""
        try:
            if not x_column or not y_column:
                # Auto-select numeric columns
                numeric_cols = df.select_dtypes(include=['number']).columns
                if len(numeric_cols) >= 2:
                    x_column = numeric_cols[0]
                    y_column = numeric_cols[1]
                else:
                    st.warning("Cannot create scatter plot: need at least 2 numeric columns")
                    return None
            
            if group_by and group_by in df.columns:
                fig = px.scatter(df, x=x_column, y=y_column, color=group_by,
                               title=f"{y_column} vs {x_column} by {group_by}")
            else:
                fig = px.scatter(df, x=x_column, y=y_column,
                               title=f"{y_column} vs {x_column}")
            
            fig.update_layout(
                xaxis_title=x_column,
                yaxis_title=y_column,
                showlegend=True if group_by else False
            )
            
            return fig
            
        except Exception as e:
            logger.error(f"Error creating scatter plot: {e}")
            return None
    
    def _create_histogram(self, df: pd.DataFrame, x_column: str, **kwargs) -> go.Figure:
        """Create histogram using Plotly"""
        try:
            if not x_column:
                # Auto-select numeric column
                numeric_cols = df.select_dtypes(include=['number']).columns
                if len(numeric_cols) > 0:
                    x_column = numeric_cols[0]
                else:
                    st.warning("Cannot create histogram: need numeric column")
                    return None
            
            fig = px.histogram(df, x=x_column, title=f"Distribution of {x_column}")
            fig.update_layout(
                xaxis_title=x_column,
                yaxis_title="Count"
            )
            
            return fig
            
        except Exception as e:
            logger.error(f"Error creating histogram: {e}")
            return None
    
    def _create_pie_chart(self, df: pd.DataFrame, x_column: str, y_column: str, **kwargs) -> go.Figure:
        """Create pie chart using Plotly"""
        try:
            if not x_column:
                # Auto-select categorical column
                categorical_cols = df.select_dtypes(include=['object', 'category']).columns
                if len(categorical_cols) > 0:
                    x_column = categorical_cols[0]
                else:
                    st.warning("Cannot create pie chart: need categorical column")
                    return None
            
            # Count values
            value_counts = df[x_column].value_counts()
            
            fig = px.pie(values=value_counts.values, names=value_counts.index,
                        title=f"Distribution of {x_column}")
            
            return fig
            
        except Exception as e:
            logger.error(f"Error creating pie chart: {e}")
            return None
    
    def _create_heatmap(self, df: pd.DataFrame, **kwargs) -> go.Figure:
        """Create correlation heatmap using Plotly"""
        try:
            # Select only numeric columns
            numeric_df = df.select_dtypes(include=['number'])
            
            if numeric_df.empty:
                st.warning("Cannot create heatmap: no numeric columns available")
                return None
            
            # Calculate correlation matrix
            corr_matrix = numeric_df.corr()
            
            fig = px.imshow(corr_matrix, 
                           text_auto=True,
                           aspect="auto",
                           title="Correlation Heatmap")
            
            return fig
            
        except Exception as e:
            logger.error(f"Error creating heatmap: {e}")
            return None
    
    def _create_box_plot(self, df: pd.DataFrame, x_column: str, y_column: str, **kwargs) -> go.Figure:
        """Create box plot using Plotly"""
        try:
            if not y_column:
                # Auto-select numeric column
                numeric_cols = df.select_dtypes(include=['number']).columns
                if len(numeric_cols) > 0:
                    y_column = numeric_cols[0]
                else:
                    st.warning("Cannot create box plot: need numeric column")
                    return None
            
            if x_column and x_column in df.columns:
                fig = px.box(df, x=x_column, y=y_column,
                           title=f"Box Plot: {y_column} by {x_column}")
            else:
                fig = px.box(df, y=y_column, title=f"Box Plot: {y_column}")
            
            return fig
            
        except Exception as e:
            logger.error(f"Error creating box plot: {e}")
            return None
    
    def _create_violin_plot(self, df: pd.DataFrame, x_column: str, y_column: str, **kwargs) -> go.Figure:
        """Create violin plot using Plotly"""
        try:
            if not y_column:
                # Auto-select numeric column
                numeric_cols = df.select_dtypes(include=['number']).columns
                if len(numeric_cols) > 0:
                    y_column = numeric_cols[0]
                else:
                    st.warning("Cannot create violin plot: need numeric column")
                    return None
            
            if x_column and x_column in df.columns:
                fig = px.violin(df, x=x_column, y=y_column,
                              title=f"Violin Plot: {y_column} by {x_column}")
            else:
                fig = px.violin(df, y=y_column, title=f"Violin Plot: {y_column}")
            
            return fig
            
        except Exception as e:
            logger.error(f"Error creating violin plot: {e}")
            return None
    
    def _auto_detect_chart(self, df: pd.DataFrame, x_column: str, y_column: str, 
                          group_by: str = None, **kwargs) -> go.Figure:
        """Auto-detect best chart type based on data"""
        try:
            numeric_cols = df.select_dtypes(include=['number']).columns
            categorical_cols = df.select_dtypes(include=['object', 'category']).columns
            date_cols = df.select_dtypes(include=['datetime64']).columns
            
            # Auto-select columns if not provided
            if not x_column and not y_column:
                if len(categorical_cols) > 0 and len(numeric_cols) > 0:
                    x_column = categorical_cols[0]
                    y_column = numeric_cols[0]
                elif len(numeric_cols) >= 2:
                    x_column = numeric_cols[0]
                    y_column = numeric_cols[1]
                elif len(numeric_cols) == 1:
                    y_column = numeric_cols[0]
            
            # Determine chart type based on data characteristics
            if len(date_cols) > 0 and len(numeric_cols) > 0:
                # Time series data - use line chart
                return self._create_line_chart(df, date_cols[0], y_column or numeric_cols[0], group_by)
            elif len(categorical_cols) > 0 and len(numeric_cols) > 0:
                # Categorical vs numeric - use bar chart
                return self._create_bar_chart(df, categorical_cols[0], y_column or numeric_cols[0], group_by)
            elif len(numeric_cols) >= 2:
                # Two numeric columns - use scatter plot
                return self._create_scatter_plot(df, numeric_cols[0], numeric_cols[1], group_by)
            elif len(numeric_cols) == 1:
                # Single numeric column - use histogram
                return self._create_histogram(df, numeric_cols[0])
            elif len(categorical_cols) > 0:
                # Single categorical column - use pie chart
                return self._create_pie_chart(df, categorical_cols[0], None)
            else:
                # Fallback to correlation heatmap
                return self._create_heatmap(df)
                
        except Exception as e:
            logger.error(f"Error in auto-detect chart: {e}")
            return None
    
    def create_dashboard(self, df: pd.DataFrame, insights: List[str] = None) -> None:
        """Create a comprehensive dashboard with multiple visualizations"""
        try:
            st.subheader("📊 Data Dashboard")
            
            # Display basic statistics
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Rows", len(df))
            with col2:
                st.metric("Total Columns", len(df.columns))
            with col3:
                numeric_cols = df.select_dtypes(include=['number']).columns
                st.metric("Numeric Columns", len(numeric_cols))
            with col4:
                categorical_cols = df.select_dtypes(include=['object', 'category']).columns
                st.metric("Categorical Columns", len(categorical_cols))
            
            # Create multiple visualizations
            numeric_cols = df.select_dtypes(include=['number']).columns
            categorical_cols = df.select_dtypes(include=['object', 'category']).columns
            
            if len(numeric_cols) > 0 and len(categorical_cols) > 0:
                # Bar chart
                st.subheader("📈 Categorical vs Numeric Analysis")
                bar_fig = self._create_bar_chart(df, categorical_cols[0], numeric_cols[0])
                if bar_fig:
                    st.plotly_chart(bar_fig, use_container_width=True)
            
            if len(numeric_cols) >= 2:
                # Scatter plot
                st.subheader("🔍 Correlation Analysis")
                scatter_fig = self._create_scatter_plot(df, numeric_cols[0], numeric_cols[1])
                if scatter_fig:
                    st.plotly_chart(scatter_fig, use_container_width=True)
            
            if len(numeric_cols) > 1:
                # Correlation heatmap
                st.subheader("🔥 Correlation Heatmap")
                heatmap_fig = self._create_heatmap(df)
                if heatmap_fig:
                    st.plotly_chart(heatmap_fig, use_container_width=True)
            
            # Display insights if provided
            if insights:
                st.subheader("💡 Insights")
                for insight in insights:
                    st.info(insight)
                    
        except Exception as e:
            logger.error(f"Error creating dashboard: {e}")
            st.error(f"Error creating dashboard: {e}")
    
    def get_chart_suggestions(self, df: pd.DataFrame) -> List[str]:
        """Get suggestions for chart types based on data"""
        suggestions = []
        
        numeric_cols = df.select_dtypes(include=['number']).columns
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns
        date_cols = df.select_dtypes(include=['datetime64']).columns
        
        if len(categorical_cols) > 0 and len(numeric_cols) > 0:
            suggestions.append("Bar Chart - Compare numeric values across categories")
        
        if len(numeric_cols) >= 2:
            suggestions.append("Scatter Plot - Explore relationships between numeric variables")
        
        if len(date_cols) > 0 and len(numeric_cols) > 0:
            suggestions.append("Line Chart - Show trends over time")
        
        if len(numeric_cols) > 0:
            suggestions.append("Histogram - Show distribution of numeric data")
        
        if len(categorical_cols) > 0:
            suggestions.append("Pie Chart - Show proportions of categorical data")
        
        if len(numeric_cols) > 1:
            suggestions.append("Correlation Heatmap - Show relationships between numeric variables")
        
        return suggestions
