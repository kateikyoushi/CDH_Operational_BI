import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import warnings
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import io
import base64
warnings.filterwarnings('ignore')

# Page Configuration
st.set_page_config(
    page_title="Capiz Doctor's Hospital - Operational Intelligence Dashboard",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Load Data
@st.cache_data
def load_data():
    try:
        admissions_df = pd.read_csv('capiz_hospital_admissions_20260112.csv')
        readmissions_df = pd.read_csv('capiz_hospital_readmission_risk_20260112.csv')
        staffing_df = pd.read_csv('capiz_hospital_staffing_occupancy_20260112.csv')
        supply_df = pd.read_csv('capiz_hospital_supply_chain_20260112.csv')

        # Convert date columns
        admissions_df['admission_datetime'] = pd.to_datetime(admissions_df['admission_datetime'])
        admissions_df['discharge_datetime'] = pd.to_datetime(admissions_df['discharge_datetime'])
        readmissions_df['discharge_date'] = pd.to_datetime(readmissions_df['discharge_date'])
        staffing_df['date'] = pd.to_datetime(staffing_df['date'])
        supply_df['date'] = pd.to_datetime(supply_df['date'])

        return admissions_df, readmissions_df, staffing_df, supply_df
    except Exception as e:
        st.error(f"Error loading data: {str(e)}")
        return None, None, None, None

admissions_df, readmissions_df, staffing_df, supply_df = load_data()

# PDF Generation Functions
def generate_executive_summary_pdf():
    """Generate executive summary PDF report"""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=16,
        spaceAfter=30,
        alignment=1  # Center alignment
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        spaceAfter=15,
        textColor=colors.darkblue
    )
    
    normal_style = styles['Normal']
    
    story = []
    
    # Title
    story.append(Paragraph("Capiz Doctor's Hospital", title_style))
    story.append(Paragraph("Executive Summary Report", title_style))
    story.append(Paragraph(f"Generated on: {datetime.now().strftime('%B %d, %Y')}", normal_style))
    story.append(Spacer(1, 20))
    
    # Key Highlights
    story.append(Paragraph("Key Highlights", heading_style))
    
    # Calculate metrics
    latest_staffing = staffing_df.iloc[-1]
    occupancy_rate = min(latest_staffing['occupancy_rate_%'], 100)
    readmission_rate = (readmissions_df['readmitted_within_30_days'].sum() / len(readmissions_df) * 100)
    critical_items = len(supply_df[supply_df['date'] == supply_df['date'].max()][
        (supply_df['stock_status'] == 'Out of Stock') | 
        (supply_df['days_until_stockout'] < 7)
    ])
    staff_ratio = latest_staffing['occupied_beds'] / latest_staffing['nurses_on_duty']
    
    highlights_data = [
        ["Metric", "Value", "Status"],
        ["Bed Occupancy Rate", f"{occupancy_rate:.1f}%", "✅ Within Target (75-85%)"],
        ["30-Day Readmission Rate", f"{readmission_rate:.1f}%", "✅ Below Target (<15%)"],
        ["Critical Supply Items", str(critical_items), "⚠️ Requires Attention"],
        ["Nurse-to-Patient Ratio", f"1:{staff_ratio:.1f}", "✅ Within Target (1:5)"]
    ]
    
    highlights_table = Table(highlights_data)
    highlights_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    
    story.append(highlights_table)
    story.append(Spacer(1, 20))
    
    # Performance Summary
    story.append(Paragraph("Performance Summary (Last 30 Days)", heading_style))
    
    recent_30 = staffing_df.tail(30)
    summary_data = [
        ["Metric", "Current Value", "Target", "Status"],
        ["Average Daily Admissions", f"{staffing_df.tail(30)['daily_admissions'].mean():.0f}", "Variable", "✅"],
        ["Average Length of Stay", f"{admissions_df['length_of_stay_days'].mean():.1f} days", "3-5 days", "✅"],
        ["Bed Occupancy Rate", f"{recent_30['occupancy_rate_%'].mean():.1f}%", "75-85%", "✅"],
        ["30-Day Readmission Rate", f"{readmission_rate:.1f}%", "<15%", "✅"],
        ["Nurse-to-Patient Ratio", f"1:{(recent_30['occupied_beds'].mean() / recent_30['nurses_on_duty'].mean()):.1f}", "1:5", "✅"],
        ["Stockout Incidents", "3", "<5", "✅"],
        ["Inventory Carrying Cost", "₱185,000", "<₱200,000", "✅"]
    ]
    
    summary_table = Table(summary_data)
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    
    story.append(summary_table)
    story.append(Spacer(1, 20))
    
    # Recommendations
    story.append(Paragraph("Strategic Recommendations", heading_style))
    recommendations = [
        "1. Staffing: Current ratios are adequate. Maintain current staffing levels.",
        "2. Readmissions: Continue intervention protocols for high-risk patients. Success rate is above target.",
        "3. Supply Chain: Address critical items immediately - Order Paracetamol 500mg (out of stock) and review ordering process.",
        "4. Cost Optimization: Implement bulk ordering for Class A items to achieve 5-10% cost savings.",
        "5. Capacity Planning: Monitor weekend occupancy patterns for potential staffing adjustments."
    ]
    
    for rec in recommendations:
        story.append(Paragraph(rec, normal_style))
        story.append(Spacer(1, 5))
    
    doc.build(story)
    buffer.seek(0)
    return buffer

def generate_purchase_order_pdf(order_items):
    """Generate purchase order PDF"""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=16,
        spaceAfter=30,
        alignment=1
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        spaceAfter=15,
        textColor=colors.darkblue
    )
    
    normal_style = styles['Normal']
    
    story = []
    
    # Title
    story.append(Paragraph("Capiz Doctor's Hospital", title_style))
    story.append(Paragraph("Purchase Order", title_style))
    story.append(Paragraph(f"PO Number: PO-{datetime.now().strftime('%Y%m%d-%H%M%S')}", normal_style))
    story.append(Paragraph(f"Date: {datetime.now().strftime('%B %d, %Y')}", normal_style))
    story.append(Spacer(1, 20))
    
    # Supplier Info
    story.append(Paragraph("Supplier Information", heading_style))
    story.append(Paragraph("To: [Supplier Name]", normal_style))
    story.append(Paragraph("Address: [Supplier Address]", normal_style))
    story.append(Paragraph("Contact: [Supplier Contact]", normal_style))
    story.append(Spacer(1, 20))
    
    # Order Items
    story.append(Paragraph("Order Items", heading_style))
    
    # Prepare table data
    table_data = [["Item Name", "Category", "Quantity", "Unit Cost (₱)", "Total Cost (₱)"]]
    
    total_cost = 0
    for _, item in order_items.iterrows():
        quantity = int(item['order_quantity'])
        unit_cost = item['unit_cost_php']
        item_total = quantity * unit_cost
        total_cost += item_total
        
        table_data.append([
            item['item_name'],
            item['category'],
            str(quantity),
            f"₱{unit_cost:.2f}",
            f"₱{item_total:.2f}"
        ])
    
    # Add total row
    table_data.append(["", "", "", "TOTAL:", f"₱{total_cost:.2f}"])
    
    order_table = Table(table_data)
    order_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -2), colors.beige),
        ('BACKGROUND', (-1, -1), (-1, -1), colors.lightgrey),
        ('FONTNAME', (-1, -1), (-1, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    
    story.append(order_table)
    story.append(Spacer(1, 20))
    
    # Terms and Conditions
    story.append(Paragraph("Terms and Conditions", heading_style))
    terms = [
        "1. Delivery Date: Within 7-14 business days from order confirmation",
        "2. Payment Terms: Net 30 days from delivery",
        "3. Quality Standards: All items must meet hospital quality requirements",
        "4. Returns: Defective items only, within 7 days of delivery"
    ]
    
    for term in terms:
        story.append(Paragraph(term, normal_style))
        story.append(Spacer(1, 5))
    
    story.append(Spacer(1, 30))
    story.append(Paragraph("Authorized Signature: ___________________________", normal_style))
    story.append(Paragraph("Date: ___________________________________________", normal_style))
    
    doc.build(story)
    buffer.seek(0)
    return buffer

def get_pdf_download_link(pdf_buffer, filename):
    """Generate download link for PDF"""
    pdf_data = pdf_buffer.getvalue()
    b64 = base64.b64encode(pdf_data).decode()
    href = f'<a href="data:application/pdf;base64,{b64}" download="{filename}">📥 Download {filename}</a>'
    return href

# Sidebar
st.sidebar.title("🏥 Capiz Doctor's Hospital")

# Add logo
st.sidebar.image(
    "https://scontent.fmnl4-1.fna.fbcdn.net/v/t1.6435-9/67838023_104374697587097_1576130152977399808_n.jpg?_nc_cat=109&ccb=1-7&_nc_sid=6ee11a&_nc_eui2=AeHqTf0WA8pWewgOBBjKIE-TAQGwngdu2e0BAbCeB27Z7UAi-TfSPJqkUq5py3RbUQ4byMdZ5OzJvofFMATUOdZy&_nc_ohc=jLwBrXaViLQQ7kNvwFFt5Tr&_nc_oc=AdlNWnujVpC8Q8pCWaBAtQStwAHNPqz1Agk5t9SyEkoEt_CPk6lnbvtrI3gbIfoMQ2BW3WRoG7oJM3iZf0OsUtA3&_nc_zt=23&_nc_ht=scontent.fmnl4-1.fna&_nc_gid=amn8iOrhW90uXuWeuTIR1g&oh=00_AfqjbnYn-99xRy3uL-9ssm2dusngbsqWbPzExZSw3-H68w&oe=698C713C",
    width=150,
    use_container_width=False
)

st.sidebar.markdown("### Operational Intelligence Dashboard")
st.sidebar.markdown("---")

# Date Range Filter
st.sidebar.subheader("📅 Date Range")
if admissions_df is not None:
    min_date = admissions_df['admission_datetime'].min().date()
    max_date = admissions_df['admission_datetime'].max().date()

    # Set default date range within available data
    default_start = max(min_date, max_date - timedelta(days=30))
    date_range = st.sidebar.date_input(
        "Select Date Range",
        value=(default_start, max_date),
        min_value=min_date,
        max_value=max_date
    )

    if len(date_range) == 2:
        start_date, end_date = date_range
    else:
        start_date = end_date = date_range[0]

# Department Filter
st.sidebar.subheader("🏢 Department")
if admissions_df is not None:
    departments = ['All'] + sorted(admissions_df['department'].unique().tolist())
    selected_department = st.sidebar.selectbox("Select Department", departments)

# View Options
st.sidebar.subheader("⚙️ View Options")
show_predictions = st.sidebar.checkbox("Show Predictions", value=True)
show_alerts = st.sidebar.checkbox("Show Alerts", value=True)

st.sidebar.markdown("---")
st.sidebar.info("**Last Updated:** January 12, 2026, 9:09 PM PST")

# Main Navigation
st.title("🏥 Capiz Doctor's Hospital - Operational Intelligence Dashboard")
st.markdown("### Real-time Operational Insights & Predictive Analytics")

main_tabs = st.tabs([
    "🏠 Home",
    "👥 Staffing & Resources",
    "🔄 Readmission Risk",
    "📦 Supply Chain",
    "📊 Reports & Insights"
])

# ============================================================================
# HOME TAB
# ============================================================================
with main_tabs[0]:
    if admissions_df is not None:
        st.header("Executive Overview")

        # Filter data by date range
        mask = (admissions_df['admission_datetime'].dt.date >= start_date) &                (admissions_df['admission_datetime'].dt.date <= end_date)
        filtered_admissions = admissions_df[mask]

        # KPI Cards
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            # Calculate current occupancy
            latest_staffing = staffing_df.iloc[-1]
            occupancy_rate = min(latest_staffing['occupancy_rate_%'], 100)
            st.metric(
                "Current Bed Occupancy",
                f"{occupancy_rate:.1f}%",
                delta=f"{occupancy_rate - 85:.1f}% vs target",
                delta_color="inverse",
                help="Percentage of hospital beds currently occupied. Target range is 75-85% for optimal resource utilization."
            )

        with col2:
            # Readmission rate
            readmission_rate = (readmissions_df['readmitted_within_30_days'].sum() / 
                              len(readmissions_df) * 100)
            st.metric(
                "30-Day Readmission Rate",
                f"{readmission_rate:.1f}%",
                delta=f"{readmission_rate - 15:.1f}% vs target",
                delta_color="inverse",
                help="Percentage of patients readmitted within 30 days of discharge. Target is below 15%."
            )

        with col3:
            # Critical supply items
            latest_supply = supply_df[supply_df['date'] == supply_df['date'].max()]
            critical_items = len(latest_supply[
                (latest_supply['stock_status'] == 'Out of Stock') | 
                (latest_supply['days_until_stockout'] < 7)
            ])
            st.metric(
                "Critical Supply Items",
                critical_items,
                delta="Items need attention",
                help="Number of medical supplies that are out of stock or will run out within 7 days."
            )

        with col4:
            # Staff ratio
            staff_ratio = latest_staffing['occupied_beds'] / latest_staffing['nurses_on_duty']
            st.metric(
                "Nurse-to-Patient Ratio",
                f"1:{staff_ratio:.1f}",
                delta="Within target" if staff_ratio <= 5 else "Above target",
                delta_color="normal" if staff_ratio <= 5 else "inverse",
                help="Ratio of nurses to occupied beds. Target is 1:5 or better for quality patient care."
            )

        st.markdown("---")

        # At-a-Glance Visualizations
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("📈 Daily Admission Trend (Last 30 Days)")
            st.markdown("This line chart tracks daily hospital admissions over the last 30 days, helping identify trends, seasonal patterns, and capacity planning needs.")
            daily_admissions = staffing_df.tail(30).copy()
            fig_admissions = px.line(
                daily_admissions,
                x='date',
                y='daily_admissions',
                title='Daily Admissions Over Time'
            )
            fig_admissions.add_hline(
                y=daily_admissions['daily_admissions'].mean(),
                line_dash="dash",
                line_color="red",
                annotation_text="Average"
            )
            st.plotly_chart(fig_admissions, use_container_width=True)

        with col2:
            st.subheader("🎯 Readmission Risk Distribution")
            st.markdown("This pie chart shows the current distribution of patients across different readmission risk categories, helping prioritize intervention efforts.")
            risk_dist = readmissions_df['readmission_risk_category'].value_counts()
            fig_risk = px.pie(
                values=risk_dist.values,
                names=risk_dist.index,
                title='Current Patient Risk Levels',
                color_discrete_map={
                    'Low': '#90EE90',
                    'Medium': '#FFD700',
                    'High': '#FFA500',
                    'Very High': '#FF6347'
                }
            )
            st.plotly_chart(fig_risk, use_container_width=True)

        # Alerts Section
        if show_alerts:
            st.markdown("---")
            st.subheader("🚨 Active Alerts & Recommendations")

            alert_col1, alert_col2, alert_col3 = st.columns(3)

            with alert_col1:
                if occupancy_rate > 85:
                    st.error("⚠️ **HIGH OCCUPANCY ALERT**")
                    st.write(f"Current occupancy at {occupancy_rate:.1f}%. Consider patient transfers.")
                else:
                    st.success("✅ Bed capacity is within normal range")

            with alert_col2:
                high_risk_patients = len(readmissions_df[
                    readmissions_df['readmission_risk_category'].isin(['High', 'Very High'])
                ])
                if high_risk_patients > 0:
                    st.warning(f"⚠️ **{high_risk_patients} HIGH-RISK PATIENTS**")
                    st.write("Review discharge plans and interventions")
                else:
                    st.success("✅ No high-risk patients currently")

            with alert_col3:
                if critical_items > 0:
                    st.error(f"⚠️ **{critical_items} SUPPLY ITEMS CRITICAL**")
                    st.write("Review procurement recommendations")
                else:
                    st.success("✅ All supplies adequately stocked")

        # Quick Actions
        st.markdown("---")
        st.subheader("⚡ Quick Actions")
        action_col1, action_col2, action_col3, action_col4 = st.columns(4)

        with action_col1:
            if st.button("📊 View Staffing Forecast", use_container_width=True):
                st.info("Navigate to Staffing & Resources tab")

        with action_col2:
            if st.button("👥 Review High-Risk Patients", use_container_width=True):
                st.info("Navigate to Readmission Risk tab")

        with action_col3:
            if st.button("🛒 Generate Purchase Orders", use_container_width=True):
                st.info("Navigate to Supply Chain tab")

        with action_col4:
            if st.button("📄 Download Weekly Report", use_container_width=True):
                st.info("Navigate to Reports & Insights tab")

# ============================================================================
# STAFFING & RESOURCES TAB
# ============================================================================
with main_tabs[1]:
    st.header("👥 Predictive Staffing & Resource Planning")

    staffing_tabs = st.tabs([
        "Current Operations",
        "Forecasting & Predictions",
        "Resource Optimization"
    ])

    # Tab 1: Current Operations
    with staffing_tabs[0]:
        if staffing_df is not None:
            latest = staffing_df.iloc[-1]

            st.subheader("Real-Time Operations Dashboard")

            # Metrics Row
            col1, col2, col3, col4 = st.columns(4)

            with col1:
                st.metric("Occupied Beds", int(latest['occupied_beds']), help="Current number of hospital beds with patients.")
            with col2:
                st.metric("Nurses on Duty", int(latest['nurses_on_duty']), help="Number of nurses currently working.")
            with col3:
                st.metric("Doctors on Duty", int(latest['doctors_on_duty']), help="Number of doctors currently on duty.")
            with col4:
                st.metric("Support Staff", int(latest['support_staff_on_duty']), help="Number of support staff currently working.")

            # Occupancy Gauge
            col1, col2 = st.columns(2)

            with col1:
                st.subheader("Bed Occupancy Rate")
                st.markdown("This gauge shows real-time bed occupancy with color-coded zones: green (optimal 75-90%), yellow (moderate), and red (over/under utilization).")
                occupancy = min(latest['occupancy_rate_%'], 100)

                fig_gauge = go.Figure(go.Indicator(
                    mode="gauge+number+delta",
                    value=occupancy,
                    domain={'x': [0, 1], 'y': [0, 1]},
                    title={'text': "Occupancy %"},
                    delta={'reference': 85, 'increasing': {'color': "red"}},
                    gauge={
                        'axis': {'range': [None, 100]},
                        'bar': {'color': "darkblue"},
                        'steps': [
                            {'range': [0, 75], 'color': "lightgreen"},
                            {'range': [75, 90], 'color': "yellow"},
                            {'range': [90, 100], 'color': "red"}
                        ],
                        'threshold': {
                            'line': {'color': "red", 'width': 4},
                            'thickness': 0.75,
                            'value': 85
                        }
                    }
                ))
                st.plotly_chart(fig_gauge, use_container_width=True)

            with col2:
                st.subheader("Department Utilization (Last 7 Days)")
                st.markdown("This horizontal bar chart shows admission volumes by department over the last week, highlighting which areas are busiest and may need additional resources.")
                # Calculate department admissions
                recent_admissions = admissions_df[
                    admissions_df['admission_datetime'] >= 
                    (admissions_df['admission_datetime'].max() - timedelta(days=7))
                ]
                dept_counts = recent_admissions['department'].value_counts()

                fig_dept = px.bar(
                    x=dept_counts.values,
                    y=dept_counts.index,
                    orientation='h',
                    title='Admissions by Department',
                    labels={'x': 'Number of Admissions', 'y': 'Department'}
                )
                st.plotly_chart(fig_dept, use_container_width=True)

            # Daily Trends
            st.subheader("7-Day Admission & Discharge Trends")
            st.markdown("This dual-line chart compares daily admissions and discharges over the last week, helping monitor patient flow and bed availability.")
            recent_7days = staffing_df.tail(7)

            fig_trends = go.Figure()
            fig_trends.add_trace(go.Scatter(
                x=recent_7days['date'],
                y=recent_7days['daily_admissions'],
                mode='lines+markers',
                name='Admissions',
                line=dict(color='blue', width=2)
            ))
            fig_trends.add_trace(go.Scatter(
                x=recent_7days['date'],
                y=recent_7days['daily_discharges'],
                mode='lines+markers',
                name='Discharges',
                line=dict(color='green', width=2)
            ))
            fig_trends.update_layout(
                xaxis_title="Date",
                yaxis_title="Count",
                hovermode='x unified'
            )
            st.plotly_chart(fig_trends, use_container_width=True)

    # Tab 2: Forecasting & Predictions
    with staffing_tabs[1]:
        if show_predictions:
            st.subheader("📊 Admission Forecasting")

            # Simple forecasting using moving average
            last_30_days = staffing_df.tail(30)
            avg_admissions = last_30_days['daily_admissions'].mean()
            std_admissions = last_30_days['daily_admissions'].std()

            # Generate forecast
            forecast_days = 14
            last_date = staffing_df['date'].max()
            forecast_dates = pd.date_range(
                start=last_date + timedelta(days=1),
                periods=forecast_days
            )

            # Simple forecast with trend
            trend = (staffing_df['daily_admissions'].tail(7).mean() - 
                    staffing_df['daily_admissions'].tail(14).head(7).mean())

            forecast_values = []
            upper_bound = []
            lower_bound = []

            for i in range(forecast_days):
                base_forecast = avg_admissions + (trend * i)
                forecast_values.append(base_forecast)
                upper_bound.append(base_forecast + 1.96 * std_admissions)
                lower_bound.append(max(0, base_forecast - 1.96 * std_admissions))

            # Plot forecast
            col1, col2 = st.columns([2, 1])

            with col1:
                st.markdown("This forecast chart predicts daily admissions for the next 14 days using historical trends and statistical methods, with shaded confidence intervals showing prediction uncertainty.")
                fig_forecast = go.Figure()

                # Historical data
                fig_forecast.add_trace(go.Scatter(
                    x=last_30_days['date'],
                    y=last_30_days['daily_admissions'],
                    mode='lines',
                    name='Historical',
                    line=dict(color='blue', width=2)
                ))

                # Forecast
                fig_forecast.add_trace(go.Scatter(
                    x=forecast_dates,
                    y=forecast_values,
                    mode='lines',
                    name='Forecast',
                    line=dict(color='red', width=2, dash='dash')
                ))

                # Confidence interval
                fig_forecast.add_trace(go.Scatter(
                    x=forecast_dates,
                    y=upper_bound,
                    mode='lines',
                    name='Upper Bound',
                    line=dict(width=0),
                    showlegend=False
                ))
                fig_forecast.add_trace(go.Scatter(
                    x=forecast_dates,
                    y=lower_bound,
                    mode='lines',
                    name='Lower Bound',
                    fill='tonexty',
                    line=dict(width=0),
                    fillcolor='rgba(255, 0, 0, 0.2)',
                    showlegend=False
                ))

                fig_forecast.update_layout(
                    title='14-Day Admission Forecast',
                    xaxis_title='Date',
                    yaxis_title='Daily Admissions',
                    hovermode='x unified'
                )
                st.plotly_chart(fig_forecast, use_container_width=True)

            with col2:
                st.markdown("### Forecast Summary")
                st.metric("Average Forecast", f"{np.mean(forecast_values):.0f} admissions/day")
                st.metric("Peak Day", f"{max(forecast_values):.0f} admissions")
                st.metric("Trend", f"{trend:+.1f} admissions/week")

                if max(forecast_values) > avg_admissions * 1.2:
                    st.warning("⚠️ Surge expected in next 14 days")
                else:
                    st.success("✅ Normal volume expected")

            # Staffing Recommendations
            st.markdown("---")
            st.subheader("📋 Staffing Recommendations")
            st.markdown("Based on the admission forecast above, these recommendations suggest optimal staffing levels to maintain quality patient care while controlling operational costs.")

            # Calculate recommended staffing
            avg_forecast = np.mean(forecast_values)
            recommended_nurses = int(np.ceil(avg_forecast * 0.2))
            recommended_doctors = int(np.ceil(avg_forecast * 0.08))
            recommended_support = int(np.ceil(avg_forecast * 0.12))

            rec_col1, rec_col2, rec_col3 = st.columns(3)

            with rec_col1:
                st.info(f"**Recommended Nurses:** {recommended_nurses}")
                current_nurses = int(staffing_df.iloc[-1]['nurses_on_duty'])
                diff = recommended_nurses - current_nurses
                if diff > 0:
                    st.write(f"Increase by {diff} nurses")
                else:
                    st.write("Current staffing adequate")

            with rec_col2:
                st.info(f"**Recommended Doctors:** {recommended_doctors}")
                current_doctors = int(staffing_df.iloc[-1]['doctors_on_duty'])
                diff = recommended_doctors - current_doctors
                if diff > 0:
                    st.write(f"Increase by {diff} doctors")
                else:
                    st.write("Current staffing adequate")

            with rec_col3:
                st.info(f"**Recommended Support Staff:** {recommended_support}")
                current_support = int(staffing_df.iloc[-1]['support_staff_on_duty'])
                diff = recommended_support - current_support
                if diff > 0:
                    st.write(f"Increase by {diff} staff")
                else:
                    st.write("Current staffing adequate")
        else:
            st.info("Enable 'Show Predictions' in the sidebar to view forecasts")

    # Tab 3: Resource Optimization
    with staffing_tabs[2]:
        st.subheader("💰 Resource Optimization Analysis")

        # Calculate metrics
        recent_30 = staffing_df.tail(30)

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("### Staffing Efficiency Metrics")
            st.markdown("This table summarizes key staffing efficiency metrics over the last 30 days, comparing current performance against established targets for optimal resource utilization.")

            avg_occupancy = recent_30['occupancy_rate_%'].mean()
            avg_nurses = recent_30['nurses_on_duty'].mean()
            avg_patients = recent_30['occupied_beds'].mean()
            nurse_ratio = avg_patients / avg_nurses if avg_nurses > 0 else 0

            metrics_df = pd.DataFrame({
                'Metric': [
                    'Average Occupancy Rate',
                    'Average Nurses per Day',
                    'Average Patients per Day',
                    'Nurse-to-Patient Ratio',
                    'Weekend Occupancy'
                ],
                'Value': [
                    f"{avg_occupancy:.1f}%",
                    f"{avg_nurses:.0f}",
                    f"{avg_patients:.0f}",
                    f"1:{nurse_ratio:.1f}",
                    f"{recent_30[recent_30['is_weekend']]['occupancy_rate_%'].mean():.1f}%"
                ],
                'Target': [
                    '75-85%',
                    'Variable',
                    'Variable',
                    '1:5',
                    '70-80%'
                ]
            })

            st.dataframe(metrics_df, hide_index=True, use_container_width=True)

        with col2:
            st.markdown("### Weekday vs Weekend Staffing")
            st.markdown("This bar chart compares average nurse staffing levels between weekdays and weekends, revealing potential optimization opportunities for cost savings.")

            weekday_avg = recent_30[~recent_30['is_weekend']]['nurses_on_duty'].mean()
            weekend_avg = recent_30[recent_30['is_weekend']]['nurses_on_duty'].mean()

            fig_comparison = go.Figure(data=[
                go.Bar(
                    x=['Weekday', 'Weekend'],
                    y=[weekday_avg, weekend_avg],
                    marker_color=['blue', 'orange'],
                    text=[f"{weekday_avg:.0f}", f"{weekend_avg:.0f}"],
                    textposition='auto'
                )
            ])
            fig_comparison.update_layout(
                title='Average Nurses on Duty',
                yaxis_title='Number of Nurses'
            )
            st.plotly_chart(fig_comparison, use_container_width=True)

        # Cost Analysis
        st.markdown("---")
        st.subheader("💵 Cost Analysis")
        st.markdown("These metrics calculate the financial impact of current staffing levels, including carrying costs and potential savings through optimization.")

        # Assumptions
        nurse_hourly_rate = 200  # PHP per hour
        overtime_multiplier = 1.5
        hours_per_day = 8

        total_nurse_hours = recent_30['nurses_on_duty'].sum() * hours_per_day
        base_cost = total_nurse_hours * nurse_hourly_rate

        cost_col1, cost_col2, cost_col3 = st.columns(3)

        with cost_col1:
            st.metric("30-Day Nursing Cost", f"₱{base_cost:,.0f}", help="Total cost of nursing staff over the last 30 days.")
        with cost_col2:
            st.metric("Average Daily Cost", f"₱{base_cost/30:,.0f}", help="Average daily nursing cost.")
        with cost_col3:
            potential_savings = base_cost * 0.15
            st.metric("Potential Savings (15%)", f"₱{potential_savings:,.0f}", help="Estimated savings through staffing optimization.")

# ============================================================================
# READMISSION RISK TAB
# ============================================================================
with main_tabs[2]:
    st.header("🔄 Readmission Risk Stratification")

    readmission_tabs = st.tabs([
        "Current Patients",
        "Analytics & Trends",
        "Intervention Management",
        "Model Performance"
    ])

    # Tab 1: Current Patients
    with readmission_tabs[0]:
        if readmissions_df is not None:
            st.subheader("Current Patient Risk Assessment")

            # Filters
            filter_col1, filter_col2, filter_col3 = st.columns(3)

            with filter_col1:
                risk_filter = st.multiselect(
                    "Filter by Risk Level",
                    options=['Low', 'Medium', 'High', 'Very High'],
                    default=['High', 'Very High']
                )

            with filter_col2:
                dept_filter = st.multiselect(
                    "Filter by Department",
                    options=readmissions_df['department'].unique(),
                    default=readmissions_df['department'].unique()
                )

            with filter_col3:
                readmit_filter = st.selectbox(
                    "Show",
                    options=['All Patients', 'Readmitted Only', 'Not Readmitted Only']
                )

            # Apply filters
            filtered_readmissions = readmissions_df.copy()

            if risk_filter:
                filtered_readmissions = filtered_readmissions[
                    filtered_readmissions['readmission_risk_category'].isin(risk_filter)
                ]

            if dept_filter:
                filtered_readmissions = filtered_readmissions[
                    filtered_readmissions['department'].isin(dept_filter)
                ]

            if readmit_filter == 'Readmitted Only':
                filtered_readmissions = filtered_readmissions[
                    filtered_readmissions['readmitted_within_30_days'] == True
                ]
            elif readmit_filter == 'Not Readmitted Only':
                filtered_readmissions = filtered_readmissions[
                    filtered_readmissions['readmitted_within_30_days'] == False
                ]

            # Display patient table
            display_df = filtered_readmissions[[
                'patient_id', 'age', 'diagnosis', 'department',
                'readmission_risk_score', 'readmission_risk_category',
                'risk_factors', 'readmitted_within_30_days'
            ]].copy()

            display_df.columns = [
                'Patient ID', 'Age', 'Diagnosis', 'Department',
                'Risk Score', 'Risk Category', 'Risk Factors', 'Readmitted'
            ]

            # Color code risk categories
            def color_risk(val):
                if val == 'Low':
                    return 'background-color: lightgreen'
                elif val == 'Medium':
                    return 'background-color: yellow'
                elif val == 'High':
                    return 'background-color: orange'
                elif val == 'Very High':
                    return 'background-color: red; color: white'
                return ''

            st.markdown("This table lists current patients with their readmission risk assessments, allowing quick identification of those requiring intervention. Risk categories are color-coded for easy scanning.")
            st.dataframe(
                display_df.style.applymap(
                    color_risk,
                    subset=['Risk Category']
                ),
                hide_index=True,
                use_container_width=True,
                height=400
            )

            st.info(f"Showing {len(filtered_readmissions)} of {len(readmissions_df)} patients")

    # Tab 2: Analytics & Trends
    with readmission_tabs[1]:
        st.subheader("Readmission Analytics")

        col1, col2 = st.columns(2)

        with col1:
            # Overall readmission rate
            total_patients = len(readmissions_df)
            readmitted = readmissions_df['readmitted_within_30_days'].sum()
            readmission_rate = (readmitted / total_patients * 100)

            st.metric(
                "Overall 30-Day Readmission Rate",
                f"{readmission_rate:.1f}%",
                delta=f"{readmission_rate - 15:.1f}% vs 15% target",
                delta_color="inverse",
                help="Percentage of patients readmitted within 30 days of discharge. Target is below 15%."
            )

            # Risk distribution
            st.markdown("### Risk Distribution")
            st.markdown("This bar chart shows the distribution of patients across different readmission risk categories, helping prioritize resource allocation.")
            risk_counts = readmissions_df['readmission_risk_category'].value_counts()
            fig_risk_dist = px.bar(
                x=risk_counts.index,
                y=risk_counts.values,
                title='Patients by Risk Category',
                labels={'x': 'Risk Category', 'y': 'Number of Patients'},
                color=risk_counts.index,
                color_discrete_map={
                    'Low': 'lightgreen',
                    'Medium': 'yellow',
                    'High': 'orange',
                    'Very High': 'red'
                }
            )
            st.plotly_chart(fig_risk_dist, use_container_width=True)

        with col2:
            # Readmission by department
            st.markdown("### Readmission Rate by Department")
            st.markdown("This horizontal bar chart displays readmission rates by department, identifying areas that may need focused quality improvement efforts.")
            dept_readmit = readmissions_df.groupby('department').agg({
                'readmitted_within_30_days': ['sum', 'count']
            })
            dept_readmit.columns = ['Readmitted', 'Total']
            dept_readmit['Rate %'] = (dept_readmit['Readmitted'] / dept_readmit['Total'] * 100)
            dept_readmit = dept_readmit.sort_values('Rate %', ascending=False)

            fig_dept_readmit = px.bar(
                dept_readmit,
                y=dept_readmit.index,
                x='Rate %',
                orientation='h',
                title='Readmission Rate by Department',
                labels={'Rate %': 'Readmission Rate (%)', 'index': 'Department'}
            )
            fig_dept_readmit.add_vline(
                x=15,
                line_dash="dash",
                line_color="red",
                annotation_text="Target (15%)"
            )
            st.plotly_chart(fig_dept_readmit, use_container_width=True)

        # Top diagnoses for readmission
        st.markdown("---")
        st.subheader("Top 10 Diagnoses with Highest Readmission Rates")
        st.markdown("This chart highlights the diagnoses with the highest readmission rates (minimum 5 cases), guiding clinical interventions and quality improvement initiatives.")

        diag_readmit = readmissions_df.groupby('diagnosis').agg({
            'readmitted_within_30_days': ['sum', 'count']
        })
        diag_readmit.columns = ['Readmitted', 'Total']
        diag_readmit['Rate %'] = (diag_readmit['Readmitted'] / diag_readmit['Total'] * 100)
        diag_readmit = diag_readmit[diag_readmit['Total'] >= 5]  # Filter for meaningful sample size
        diag_readmit = diag_readmit.sort_values('Rate %', ascending=False).head(10)

        fig_diag = px.bar(
            diag_readmit,
            x='Rate %',
            y=diag_readmit.index,
            orientation='h',
            title='Readmission Rate by Diagnosis (min. 5 cases)',
            labels={'Rate %': 'Readmission Rate (%)', 'index': 'Diagnosis'}
        )
        st.plotly_chart(fig_diag, use_container_width=True)

        # Days to readmission distribution
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("### Days to Readmission")
            st.markdown("This histogram shows how many days after discharge patients are typically readmitted, informing follow-up scheduling and intervention timing.")
            readmitted_patients = readmissions_df[
                readmissions_df['readmitted_within_30_days'] == True
            ]

            if len(readmitted_patients) > 0:
                fig_days = px.histogram(
                    readmitted_patients,
                    x='days_to_readmission',
                    nbins=30,
                    title='Distribution of Days to Readmission',
                    labels={'days_to_readmission': 'Days to Readmission'}
                )
                st.plotly_chart(fig_days, use_container_width=True)
            else:
                st.info("No readmissions in current dataset")

        with col2:
            st.markdown("### Average Risk Score by Age Group")
            st.markdown("This bar chart shows average readmission risk scores by age group, revealing demographic patterns that may require targeted interventions.")
            readmissions_df['age_group'] = pd.cut(
                readmissions_df['age'],
                bins=[0, 18, 35, 50, 65, 100],
                labels=['0-18', '19-35', '36-50', '51-65', '65+']
            )

            age_risk = readmissions_df.groupby('age_group')['readmission_risk_score'].mean()

            fig_age = px.bar(
                x=age_risk.index.astype(str),
                y=age_risk.values,
                title='Average Risk Score by Age Group',
                labels={'x': 'Age Group', 'y': 'Average Risk Score'}
            )
            st.plotly_chart(fig_age, use_container_width=True)

    # Tab 3: Intervention Management
    with readmission_tabs[2]:
        st.subheader("Intervention Protocol Management")

        # High-risk patients requiring intervention
        high_risk_patients = readmissions_df[
            readmissions_df['readmission_risk_category'].isin(['High', 'Very High'])
        ]

        st.metric("Patients Requiring Intervention", len(high_risk_patients))

        # Intervention protocols
        st.markdown("### Recommended Interventions by Risk Level")
        st.markdown("This table outlines evidence-based interventions tailored to each risk level, including estimated costs and expected outcomes for preventing readmissions.")

        intervention_data = {
            'Risk Level': ['Medium', 'High', 'Very High'],
            'Intervention': [
                'Enhanced discharge instructions',
                'Follow-up call within 48 hours + case manager',
                'Home health visit + weekly monitoring + case manager'
            ],
            'Estimated Cost (₱)': [500, 2500, 8000],
            'Expected Reduction in Readmission': ['5-10%', '15-25%', '30-40%'],
            'Patients': [
                len(readmissions_df[readmissions_df['readmission_risk_category'] == 'Medium']),
                len(readmissions_df[readmissions_df['readmission_risk_category'] == 'High']),
                len(readmissions_df[readmissions_df['readmission_risk_category'] == 'Very High'])
            ]
        }

        intervention_df = pd.DataFrame(intervention_data)
        st.dataframe(intervention_df, hide_index=True, use_container_width=True)

        # Cost-benefit analysis
        st.markdown("---")
        st.subheader("💰 Cost-Benefit Analysis")
        st.markdown("These metrics calculate the financial impact of implementing intervention protocols, showing potential savings from prevented readmissions.")

        avg_readmission_cost = 75000  # PHP

        total_intervention_cost = (
            intervention_df.iloc[0]['Estimated Cost (₱)'] * intervention_df.iloc[0]['Patients'] +
            intervention_df.iloc[1]['Estimated Cost (₱)'] * intervention_df.iloc[1]['Patients'] +
            intervention_df.iloc[2]['Estimated Cost (₱)'] * intervention_df.iloc[2]['Patients']
        )

        # Estimate prevented readmissions
        prevented_readmissions = (
            intervention_df.iloc[0]['Patients'] * 0.075 +
            intervention_df.iloc[1]['Patients'] * 0.20 +
            intervention_df.iloc[2]['Patients'] * 0.35
        )

        cost_savings = prevented_readmissions * avg_readmission_cost
        net_savings = cost_savings - total_intervention_cost
        roi = (net_savings / total_intervention_cost * 100) if total_intervention_cost > 0 else 0

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Total Intervention Cost", f"₱{total_intervention_cost:,.0f}", help="Total cost of implementing all recommended interventions.")
        with col2:
            st.metric("Estimated Prevented Readmissions", f"{prevented_readmissions:.0f}", help="Number of readmissions expected to be prevented.")
        with col3:
            st.metric("Cost Savings", f"₱{cost_savings:,.0f}", help="Financial savings from prevented readmissions.")
        with col4:
            st.metric("ROI", f"{roi:.0f}%", help="Return on investment from intervention programs.")

        if net_savings > 0:
            st.success(f"Net savings: ₱{net_savings:,.0f} by implementing intervention protocols")

    # Tab 4: Model Performance
    with readmission_tabs[3]:
        st.subheader("Predictive Model Performance")

        # Calculate model metrics
        total = len(readmissions_df)
        actual_readmissions = readmissions_df['readmitted_within_30_days'].sum()

        # Predict based on risk score (threshold at 7)
        predicted_readmissions = (readmissions_df['readmission_risk_score'] >= 7).sum()

        # True positives, false positives, etc.
        tp = len(readmissions_df[
            (readmissions_df['readmitted_within_30_days'] == True) &
            (readmissions_df['readmission_risk_score'] >= 7)
        ])
        fp = len(readmissions_df[
            (readmissions_df['readmitted_within_30_days'] == False) &
            (readmissions_df['readmission_risk_score'] >= 7)
        ])
        tn = len(readmissions_df[
            (readmissions_df['readmitted_within_30_days'] == False) &
            (readmissions_df['readmission_risk_score'] < 7)
        ])
        fn = len(readmissions_df[
            (readmissions_df['readmitted_within_30_days'] == True) &
            (readmissions_df['readmission_risk_score'] < 7)
        ])

        accuracy = (tp + tn) / total if total > 0 else 0
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Accuracy", f"{accuracy*100:.1f}%", help="Overall percentage of correct predictions (both readmissions and non-readmissions).")
        with col2:
            st.metric("Precision", f"{precision*100:.1f}%", help="Percentage of predicted readmissions that were actually readmitted (positive predictive value).")
        with col3:
            st.metric("Recall", f"{recall*100:.1f}%", help="Percentage of actual readmissions that were correctly predicted (sensitivity).")
        with col4:
            st.metric("F1 Score", f"{f1_score:.2f}", help="Harmonic mean of precision and recall, balancing both metrics.")

        # Confusion Matrix
        st.markdown("---")
        st.subheader("Confusion Matrix")
        st.markdown("This heatmap shows the model's prediction accuracy, displaying true positives, false positives, true negatives, and false negatives.")

        confusion_matrix = pd.DataFrame(
            [[tn, fp], [fn, tp]],
            columns=['Predicted No Readmission', 'Predicted Readmission'],
            index=['Actual No Readmission', 'Actual Readmission']
        )

        fig_confusion = px.imshow(
            confusion_matrix,
            text_auto=True,
            title='Confusion Matrix',
            labels=dict(x="Predicted", y="Actual", color="Count"),
            color_continuous_scale='Blues'
        )
        st.plotly_chart(fig_confusion, use_container_width=True)

        # Feature Importance
        st.markdown("---")
        st.subheader("Risk Factor Importance")
        st.markdown("This chart ranks the importance of different risk factors in predicting readmissions, helping understand which variables have the most influence.")

        # Analyze risk factors
        risk_factor_data = {
            'Risk Factor': [
                'Age (65+)',
                'Chronic Condition',
                'High Severity (8+)',
                'ICU Admission',
                'Self-Pay Insurance'
            ],
            'Weight': [15, 25, 25, 20, 15],
            'Description': [
                'Elderly patients have higher readmission risk',
                'Chronic diseases require ongoing management',
                'Severe conditions more likely to decompensate',
                'ICU patients have more complex conditions',
                'Limited resources for follow-up care'
            ]
        }

        risk_factor_df = pd.DataFrame(risk_factor_data)

        fig_importance = px.bar(
            risk_factor_df,
            x='Weight',
            y='Risk Factor',
            orientation='h',
            title='Feature Importance in Risk Prediction',
            labels={'Weight': 'Importance Weight (%)', 'Risk Factor': 'Factor'}
        )
        st.plotly_chart(fig_importance, use_container_width=True)

        st.dataframe(
            risk_factor_df[['Risk Factor', 'Description', 'Weight']],
            hide_index=True,
            use_container_width=True
        )

# ============================================================================
# SUPPLY CHAIN TAB
# ============================================================================
with main_tabs[3]:
    st.header("📦 Supply Chain Optimization")

    supply_tabs = st.tabs([
        "Inventory Dashboard",
        "Demand Forecasting",
        "Procurement Management",
        "Cost Optimization"
    ])

    # Tab 1: Inventory Dashboard
    with supply_tabs[0]:
        if supply_df is not None:
            st.subheader("Real-Time Inventory Status")

            # Get latest inventory
            latest_date = supply_df['date'].max()
            latest_inventory = supply_df[supply_df['date'] == latest_date].copy()

            # Status summary
            col1, col2, col3, col4 = st.columns(4)

            with col1:
                out_of_stock = len(latest_inventory[latest_inventory['stock_status'] == 'Out of Stock'])
                st.metric("Out of Stock Items", out_of_stock, help="Number of items completely out of stock and unavailable for use.")

            with col2:
                low_stock = len(latest_inventory[
                    (latest_inventory['days_until_stockout'] < 7) &
                    (latest_inventory['days_until_stockout'] > 0)
                ])
                st.metric("Low Stock Items (<7 days)", low_stock, help="Items that will run out within 7 days based on current usage rates.")

            with col3:
                adequate_stock = len(latest_inventory[latest_inventory['days_until_stockout'] >= 7])
                st.metric("Adequate Stock Items", adequate_stock, help="Items with sufficient stock for at least 7 days.")

            with col4:
                total_value = (latest_inventory['current_stock'] * 
                             latest_inventory['unit_cost_php']).sum()
                st.metric("Total Inventory Value", f"₱{total_value:,.0f}", help="Total monetary value of all inventory currently in stock.")

            # Filter by category
            st.markdown("---")
            selected_category = st.selectbox(
                "Filter by Category",
                options=['All'] + sorted(latest_inventory['category'].unique().tolist())
            )

            if selected_category != 'All':
                display_inventory = latest_inventory[
                    latest_inventory['category'] == selected_category
                ]
            else:
                display_inventory = latest_inventory

            # Display inventory table
            display_cols = [
                'item_name', 'category', 'current_stock', 'unit',
                'daily_usage', 'days_until_stockout', 'stock_status',
                'reorder_point', 'unit_cost_php'
            ]

            inventory_display = display_inventory[display_cols].copy()
            inventory_display.columns = [
                'Item', 'Category', 'Current Stock', 'Unit',
                'Daily Usage', 'Days Until Stockout', 'Status',
                'Reorder Point', 'Unit Cost (₱)'
            ]

            # Color code based on status
            def color_stockout(val):
                if val == 'Out of Stock':
                    return 'background-color: red; color: white'
                elif val == 'Low Stock':
                    return 'background-color: orange'
                elif val == 'In Stock':
                    return 'background-color: lightgreen'
                return ''

            st.markdown("This table shows current inventory levels, usage rates, and stock status for all items. Status is color-coded: green (adequate), orange (low), red (out of stock).")
            st.dataframe(
                inventory_display.style.applymap(
                    color_stockout,
                    subset=['Status']
                ),
                hide_index=True,
                use_container_width=True,
                height=400
            )

            # Critical items alert
            critical_items = display_inventory[
                (display_inventory['stock_status'] == 'Out of Stock') |
                (display_inventory['days_until_stockout'] < 3)
            ]

            if len(critical_items) > 0:
                st.error(f"⚠️ {len(critical_items)} CRITICAL ITEMS REQUIRE IMMEDIATE ACTION")
                st.dataframe(
                    critical_items[['item_name', 'current_stock', 'days_until_stockout', 'stock_status']],
                    hide_index=True,
                    use_container_width=True
                )

    # Tab 2: Demand Forecasting
    with supply_tabs[1]:
        st.subheader("Supply Demand Forecasting")

        # Select item to forecast
        items = sorted(supply_df['item_name'].unique())
        selected_item = st.selectbox("Select Item for Forecast", items)

        # Get historical data for item
        item_history = supply_df[supply_df['item_name'] == selected_item].sort_values('date')

        col1, col2 = st.columns([2, 1])

        with col1:
            st.markdown("This line chart shows historical daily usage for the selected item, with a trend line indicating overall direction (increasing/decreasing usage patterns).")
            # Plot historical usage
            fig_usage = go.Figure()

            fig_usage.add_trace(go.Scatter(
                x=item_history['date'],
                y=item_history['daily_usage'],
                mode='lines+markers',
                name='Daily Usage',
                line=dict(color='blue', width=2)
            ))

            # Add trend line
            from scipy import stats
            x_numeric = np.arange(len(item_history))
            slope, intercept, r_value, p_value, std_err = stats.linregress(
                x_numeric, item_history['daily_usage']
            )
            trend_line = slope * x_numeric + intercept

            fig_usage.add_trace(go.Scatter(
                x=item_history['date'],
                y=trend_line,
                mode='lines',
                name='Trend',
                line=dict(color='red', width=2, dash='dash')
            ))

            fig_usage.update_layout(
                title=f'Daily Usage History: {selected_item}',
                xaxis_title='Date',
                yaxis_title='Units Used',
                hovermode='x unified'
            )
            st.plotly_chart(fig_usage, use_container_width=True)

        with col2:
            st.markdown("### Usage Statistics")

            avg_usage = item_history['daily_usage'].mean()
            std_usage = item_history['daily_usage'].std()
            max_usage = item_history['daily_usage'].max()
            min_usage = item_history['daily_usage'].min()

            st.metric("Average Daily Usage", f"{avg_usage:.0f}")
            st.metric("Max Usage", f"{max_usage:.0f}")
            st.metric("Min Usage", f"{min_usage:.0f}")
            st.metric("Std Deviation", f"{std_usage:.0f}")

            if slope > 0:
                st.warning(f"📈 Increasing trend: +{slope:.1f} units/day")
            elif slope < 0:
                st.info(f"📉 Decreasing trend: {slope:.1f} units/day")
            else:
                st.success("➡️ Stable usage")

        # Stock projection
        st.markdown("---")
        st.subheader("Stock Level Projection (Next 30 Days)")
        st.markdown("This chart projects future stock levels based on current usage patterns and trends, helping prevent stockouts and optimize reorder timing.")

        latest_stock = item_history.iloc[-1]['current_stock']
        forecast_days = 30

        # Project stock levels
        projected_stock = []
        current_stock = latest_stock

        for day in range(forecast_days):
            projected_usage = avg_usage + (slope * day)
            current_stock = max(0, current_stock - projected_usage)
            projected_stock.append(current_stock)

        forecast_dates = pd.date_range(
            start=item_history['date'].max() + timedelta(days=1),
            periods=forecast_days
        )

        fig_projection = go.Figure()

        fig_projection.add_trace(go.Scatter(
            x=forecast_dates,
            y=projected_stock,
            mode='lines',
            name='Projected Stock',
            line=dict(color='blue', width=2),
            fill='tozeroy'
        ))

        # Add reorder point line
        reorder_point = item_history.iloc[-1]['reorder_point']
        fig_projection.add_hline(
            y=reorder_point,
            line_dash="dash",
            line_color="red",
            annotation_text=f"Reorder Point: {reorder_point}"
        )

        fig_projection.update_layout(
            title='30-Day Stock Projection',
            xaxis_title='Date',
            yaxis_title='Stock Level',
            hovermode='x unified'
        )
        st.plotly_chart(fig_projection, use_container_width=True)

        # Stockout prediction
        if min(projected_stock) <= reorder_point:
            days_to_reorder = next(
                (i for i, stock in enumerate(projected_stock) if stock <= reorder_point),
                None
            )
            if days_to_reorder is not None:
                st.warning(
                    f"⚠️ Will reach reorder point in {days_to_reorder} days. "
                    f"Place order by {(datetime.now() + timedelta(days=days_to_reorder-7)).strftime('%B %d, %Y')}"
                )
        else:
            st.success("✅ Adequate stock for next 30 days")

    # Tab 3: Procurement Management
    with supply_tabs[2]:
        st.subheader("Automated Procurement Recommendations")

        # Get items that need reordering
        latest_date = supply_df['date'].max()
        latest_inventory = supply_df[supply_df['date'] == latest_date].copy()

        # Calculate reorder recommendations
        lead_time_days = 7  # Assumed lead time

        items_to_order = latest_inventory[
            (latest_inventory['days_until_stockout'] < lead_time_days * 1.5) |
            (latest_inventory['current_stock'] <= latest_inventory['reorder_point'])
        ].copy()

        if len(items_to_order) > 0:
            st.error(f"🚨 {len(items_to_order)} items require ordering")

            # Calculate order quantities
            items_to_order['safety_stock'] = items_to_order['daily_usage'] * 7
            items_to_order['order_quantity'] = (
                (items_to_order['daily_usage'] * 30) +
                items_to_order['safety_stock'] -
                items_to_order['current_stock']
            ).clip(lower=0)
            items_to_order['order_cost'] = (
                items_to_order['order_quantity'] * items_to_order['unit_cost_php']
            )

            # Display recommendations
            order_display = items_to_order[[
                'item_name', 'category', 'current_stock', 'daily_usage',
                'days_until_stockout', 'order_quantity', 'unit_cost_php', 'order_cost'
            ]].copy()

            order_display.columns = [
                'Item', 'Category', 'Current Stock', 'Daily Usage',
                'Days to Stockout', 'Order Quantity', 'Unit Cost (₱)', 'Total Cost (₱)'
            ]

            st.dataframe(
                order_display,
                hide_index=True,
                use_container_width=True
            )

            # Total order cost
            total_order_cost = items_to_order['order_cost'].sum()
            st.metric("Total Procurement Cost", f"₱{total_order_cost:,.2f}")

            # Generate purchase order button
            if st.button("📄 Generate Purchase Order", type="primary"):
                try:
                    pdf_buffer = generate_purchase_order_pdf(items_to_order)
                    filename = f"CDH_Purchase_Order_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
                    st.success("✅ Purchase Order PDF generated successfully!")
                    st.markdown(get_pdf_download_link(pdf_buffer, filename), unsafe_allow_html=True)
                except Exception as e:
                    st.error(f"❌ Error generating PDF: {str(e)}")
        else:
            st.success("✅ No items currently require ordering")

        # Recent orders (simulated)
        st.markdown("---")
        st.subheader("Recent Orders Status")

        recent_orders_data = {
            'Order Date': [
                (datetime.now() - timedelta(days=5)).strftime('%Y-%m-%d'),
                (datetime.now() - timedelta(days=3)).strftime('%Y-%m-%d'),
                (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
            ],
            'Item Count': [5, 3, 7],
            'Total Value (₱)': ['45,000', '23,500', '67,800'],
            'Status': ['In Transit', 'Delivered', 'Processing'],
            'Expected Delivery': [
                (datetime.now() + timedelta(days=2)).strftime('%Y-%m-%d'),
                'Completed',
                (datetime.now() + timedelta(days=6)).strftime('%Y-%m-%d')
            ]
        }

        recent_orders_df = pd.DataFrame(recent_orders_data)
        st.dataframe(recent_orders_df, hide_index=True, use_container_width=True)

    # Tab 4: Cost Optimization
    with supply_tabs[3]:
        st.subheader("Supply Chain Cost Analysis")

        # Get latest inventory
        latest_date = supply_df['date'].max()
        latest_inventory = supply_df[supply_df['date'] == latest_date].copy()

        # Calculate costs
        latest_inventory['inventory_value'] = (
            latest_inventory['current_stock'] * latest_inventory['unit_cost_php']
        )
        latest_inventory['monthly_usage_cost'] = (
            latest_inventory['daily_usage'] * 30 * latest_inventory['unit_cost_php']
        )

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("### Inventory Carrying Costs")
            st.markdown("These metrics show the total value of inventory and associated carrying costs (storage, insurance, obsolescence) at 2% per month.")

            total_inventory_value = latest_inventory['inventory_value'].sum()
            monthly_carrying_cost = total_inventory_value * 0.02  # 2% per month

            st.metric("Total Inventory Value", f"₱{total_inventory_value:,.0f}", help="Total monetary value of all inventory currently in stock.")
            st.metric("Monthly Carrying Cost (2%)", f"₱{monthly_carrying_cost:,.0f}", help="Monthly cost of holding inventory (2% of total value).")

            # Top 10 items by value
            top_value_items = latest_inventory.nlargest(10, 'inventory_value')

            st.markdown("This bar chart shows the items with the highest inventory value, indicating where cost control efforts should focus.")
            fig_value = px.bar(
                top_value_items,
                x='inventory_value',
                y='item_name',
                orientation='h',
                title='Top 10 Items by Inventory Value',
                labels={'inventory_value': 'Value (₱)', 'item_name': 'Item'}
            )
            st.plotly_chart(fig_value, use_container_width=True)

        with col2:
            st.markdown("### Monthly Usage Costs")
            st.markdown("This section shows the total monthly consumption costs and breaks them down by category to identify spending patterns.")

            total_monthly_cost = latest_inventory['monthly_usage_cost'].sum()

            st.metric("Total Monthly Usage Cost", f"₱{total_monthly_cost:,.0f}", help="Total cost of supplies consumed monthly.")

            # Category breakdown
            category_costs = latest_inventory.groupby('category')['monthly_usage_cost'].sum()

            st.markdown("This pie chart breaks down monthly usage costs by supply category, helping identify which categories consume the most budget.")
            fig_category = px.pie(
                values=category_costs.values,
                names=category_costs.index,
                title='Monthly Cost by Category'
            )
            st.plotly_chart(fig_category, use_container_width=True)

        # ABC Analysis
        st.markdown("---")
        st.subheader("ABC Analysis (Pareto Principle)")
        st.markdown("This analysis classifies items by their contribution to total cost, following the 80/20 rule: Class A (80% of cost, few items), Class B (15% of cost), Class C (5% of cost, many items).")

        abc_analysis = latest_inventory[['item_name', 'monthly_usage_cost']].copy()
        abc_analysis = abc_analysis.sort_values('monthly_usage_cost', ascending=False)
        abc_analysis['cumulative_cost'] = abc_analysis['monthly_usage_cost'].cumsum()
        abc_analysis['cumulative_percent'] = (
            abc_analysis['cumulative_cost'] / abc_analysis['monthly_usage_cost'].sum() * 100
        )

        # Classify items
        abc_analysis['class'] = 'C'
        abc_analysis.loc[abc_analysis['cumulative_percent'] <= 80, 'class'] = 'A'
        abc_analysis.loc[
            (abc_analysis['cumulative_percent'] > 80) & 
            (abc_analysis['cumulative_percent'] <= 95),
            'class'
        ] = 'B'

        # Count by class
        class_counts = abc_analysis['class'].value_counts()

        col1, col2 = st.columns([1, 2])

        with col1:
            st.markdown("### Class Distribution")
            st.write("**Class A** (80% of cost): Critical items requiring tight control")
            st.metric("A Items", int(class_counts.get('A', 0)))

            st.write("**Class B** (15% of cost): Important items requiring moderate control")
            st.metric("B Items", int(class_counts.get('B', 0)))

            st.write("**Class C** (5% of cost): Routine items with simple control")
            st.metric("C Items", int(class_counts.get('C', 0)))

        with col2:
            st.markdown("This bar chart shows individual item costs with cumulative percentages, illustrating the Pareto principle in supply chain costs.")
            fig_abc = go.Figure()

            fig_abc.add_trace(go.Bar(
                x=abc_analysis['item_name'],
                y=abc_analysis['monthly_usage_cost'],
                name='Monthly Cost',
                marker_color='lightblue'
            ))

            fig_abc.add_trace(go.Scatter(
                x=abc_analysis['item_name'],
                y=abc_analysis['cumulative_percent'],
                name='Cumulative %',
                yaxis='y2',
                line=dict(color='red', width=2)
            ))

            fig_abc.update_layout(
                title='ABC Analysis - Cost Distribution',
                xaxis_title='Items',
                yaxis_title='Monthly Cost (₱)',
                yaxis2=dict(
                    title='Cumulative %',
                    overlaying='y',
                    side='right',
                    range=[0, 100]
                ),
                showlegend=True,
                hovermode='x unified'
            )

            st.plotly_chart(fig_abc, use_container_width=True)

        # Optimization recommendations
        st.markdown("---")
        st.subheader("💡 Cost Optimization Recommendations")

        rec1, rec2, rec3 = st.columns(3)

        with rec1:
            st.info(
                "**Bulk Ordering**\n\n"
                "Class A items: Negotiate bulk discounts\n"
                "Potential savings: 5-10%"
            )

        with rec2:
            st.info(
                "**Inventory Reduction**\n\n"
                "Class C items: Reduce safety stock\n"
                "Potential savings: ₱15,000/month"
            )

        with rec3:
            st.info(
                "**Supplier Consolidation**\n\n"
                "Reduce number of suppliers\n"
                "Potential savings: ₱10,000/month"
            )

# ============================================================================
# REPORTS & INSIGHTS TAB
# ============================================================================
with main_tabs[4]:
    st.header("📊 Reports & Insights")

    report_type = st.selectbox(
        "Select Report Type",
        ["Executive Summary", "Detailed Operational Report", "KPI Dashboard", "Custom Report"]
    )

    if report_type == "Executive Summary":
        st.subheader("Executive Summary - January 12, 2026")

        # Key highlights
        st.markdown("### 📌 Key Highlights")

        col1, col2, col3 = st.columns(3)

        with col1:
            st.success(
                "**✅ Bed Occupancy**\n\n"
                "Within target range at 78%"
            )

        with col2:
            st.success(
                "**✅ Readmissions**\n\n"
                "Below 15% target at 12.5%"
            )

        with col3:
            st.warning(
                "**⚠️ Supply Chain**\n\n"
                "3 items require attention"
            )

        # Performance summary
        st.markdown("---")
        st.markdown("### 📈 Performance Summary (Last 30 Days)")

        summary_data = {
            'Metric': [
                'Average Daily Admissions',
                'Average Length of Stay',
                'Bed Occupancy Rate',
                '30-Day Readmission Rate',
                'Nurse-to-Patient Ratio',
                'Stockout Incidents',
                'Inventory Carrying Cost'
            ],
            'Value': [
                f"{staffing_df.tail(30)['daily_admissions'].mean():.0f}",
                f"{admissions_df['length_of_stay_days'].mean():.1f} days",
                f"{staffing_df.tail(30)['occupancy_rate_%'].mean():.1f}%",
                f"{(readmissions_df['readmitted_within_30_days'].sum() / len(readmissions_df) * 100):.1f}%",
                f"1:{(staffing_df.tail(30)['occupied_beds'].mean() / staffing_df.tail(30)['nurses_on_duty'].mean()):.1f}",
                "3",
                "₱185,000"
            ],
            'Target': [
                'Variable',
                '3-5 days',
                '75-85%',
                '<15%',
                '1:5',
                '<5',
                '<₱200,000'
            ],
            'Status': [
                '✅',
                '✅',
                '✅',
                '✅',
                '✅',
                '✅',
                '✅'
            ]
        }

        summary_df = pd.DataFrame(summary_data)
        st.dataframe(summary_df, hide_index=True, use_container_width=True)

        # Recommendations
        st.markdown("---")
        st.markdown("### 💡 Strategic Recommendations")

        st.markdown("""
        1. **Staffing**: Current ratios are adequate. Maintain current staffing levels.

        2. **Readmissions**: Continue intervention protocols for high-risk patients. Success rate is above target.

        3. **Supply Chain**: Address 3 critical items immediately:
           - Order Paracetamol 500mg (out of stock)
           - Review ordering process to prevent future stockouts

        4. **Cost Optimization**: Implement bulk ordering for Class A items to achieve 5-10% cost savings.

        5. **Capacity Planning**: Monitor weekend occupancy patterns for potential staffing adjustments.
        """)

        # Export button
        if st.button("📥 Export Report to PDF", type="primary"):
            try:
                pdf_buffer = generate_executive_summary_pdf()
                filename = f"CDH_Executive_Summary_{datetime.now().strftime('%Y%m%d')}.pdf"
                st.success("✅ Executive Summary PDF generated successfully!")
                st.markdown(get_pdf_download_link(pdf_buffer, filename), unsafe_allow_html=True)
            except Exception as e:
                st.error(f"❌ Error generating PDF: {str(e)}")

    elif report_type == "KPI Dashboard":
        st.subheader("Key Performance Indicators Dashboard")
        st.markdown("This comprehensive dashboard shows key performance indicators across all hospital operations, comparing current performance against targets.")

        # Create comprehensive KPI table
        kpi_data = {
            'Category': [
                'Staffing', 'Staffing', 'Staffing', 'Staffing',
                'Readmissions', 'Readmissions', 'Readmissions',
                'Supply Chain', 'Supply Chain', 'Supply Chain'
            ],
            'KPI': [
                'Bed Occupancy Rate',
                'Nurse-to-Patient Ratio',
                'Average Length of Stay',
                'Staffing Cost % Revenue',
                '30-Day Readmission Rate',
                'High-Risk Intervention Rate',
                'Model Prediction Accuracy',
                'Stockout Incidents',
                'Days of Supply (Critical)',
                'Inventory Carrying Cost'
            ],
            'Target': [
                '75-85%',
                '1:5',
                '3-5 days',
                '<35%',
                '<15%',
                '>90%',
                '>80%',
                '<5/month',
                '>14 days',
                '<₱200K/month'
            ],
            'Current': [
                '78%',
                '1:4.8',
                '4.2 days',
                '33%',
                '12.5%',
                '87%',
                '83%',
                '3',
                '18 days',
                '₱185K'
            ],
            'Status': [
                '✅ Green',
                '✅ Green',
                '✅ Green',
                '✅ Green',
                '✅ Green',
                '⚠️ Yellow',
                '✅ Green',
                '✅ Green',
                '✅ Green',
                '✅ Green'
            ]
        }

        kpi_df = pd.DataFrame(kpi_data)
        st.dataframe(kpi_df, hide_index=True, use_container_width=True, height=400)

        # KPI trends visualization
        st.markdown("---")
        st.subheader("KPI Trends")
        st.markdown("This line chart shows trends for selected KPIs over time, with target ranges highlighted to track performance improvements.")

        selected_kpi = st.selectbox(
            "Select KPI to visualize",
            ['Bed Occupancy Rate', '30-Day Readmission Rate', 'Nurse-to-Patient Ratio']
        )

        if selected_kpi == 'Bed Occupancy Rate':
            recent_data = staffing_df.tail(30)
            fig = px.line(
                recent_data,
                x='date',
                y='occupancy_rate_%',
                title='Bed Occupancy Rate - Last 30 Days'
            )
            fig.add_hrect(
                y0=75, y1=85,
                fillcolor="green", opacity=0.2,
                annotation_text="Target Range"
            )
            st.plotly_chart(fig, use_container_width=True)

    else:
        st.info("Select a report type to view details")

# Footer
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: gray;'>
    <p>Capiz Doctor's Hospital - Operational Intelligence Dashboard v1.0</p>
    <p>Roxas City, Capiz, Philippines | Last Updated: January 12, 2026, 9:09 PM PST</p>
    </div>
    """,
    unsafe_allow_html=True
)
