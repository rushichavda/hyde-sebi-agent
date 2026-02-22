"""
SEBI Reference Extraction Agent - Streamlit Demo
Professional demo interface for Hyde AI Builder Assessment
"""

import streamlit as st
import json
import sys
from pathlib import Path
import time

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.agent import SEBIReferenceAgent

# Page config
st.set_page_config(
    page_title="SEBI Reference Extraction Agent",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Force light theme
st.markdown("""
<script>
window.parent.document.querySelector('[data-testid="stAppViewContainer"]').style.background = 'linear-gradient(180deg, #F8FAFC 0%, #FFFFFF 100%)';
</script>
""", unsafe_allow_html=True)

# Custom CSS for professional styling with high contrast
st.markdown("""
<style>
    /* Force light theme globally */
    .stApp {
        background: linear-gradient(180deg, #F8FAFC 0%, #FFFFFF 100%) !important;
    }

    .main .block-container {
        background: transparent !important;
        padding-top: 3rem !important;
    }

    /* Streamlit default overrides */
    [data-testid="stAppViewContainer"] {
        background: linear-gradient(180deg, #F8FAFC 0%, #FFFFFF 100%) !important;
    }

    [data-testid="stHeader"] {
        background: transparent !important;
    }

    /* Main theme colors - High contrast professional palette */
    :root {
        --primary-dark: #0F172A;
        --primary-blue: #2563EB;
        --primary-light: #EFF6FF;
        --success-dark: #047857;
        --success-light: #D1FAE5;
        --warning-dark: #D97706;
        --warning-light: #FEF3C7;
        --danger-dark: #DC2626;
        --danger-light: #FEE2E2;
    }

    /* Header styling - Bold and clear */
    .main-header {
        background: linear-gradient(135deg, #1E40AF 0%, #3B82F6 100%);
        padding: 2.5rem;
        border-radius: 12px;
        margin-bottom: 2rem;
        box-shadow: 0 8px 16px rgba(0, 0, 0, 0.15);
    }

    .main-title {
        color: #FFFFFF;
        font-size: 2.5rem;
        font-weight: 800;
        margin: 0;
        text-align: center;
        text-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
    }

    .main-subtitle {
        color: #FFFFFF;
        font-size: 1.15rem;
        font-weight: 400;
        text-align: center;
        margin-top: 0.75rem;
        opacity: 0.95;
    }

    /* Card styling - Strong contrast */
    .stat-card {
        background: #FFFFFF;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
        border-left: 5px solid #2563EB;
        margin-bottom: 1rem;
    }

    .stat-value {
        font-size: 2.25rem;
        font-weight: 800;
        color: #0F172A;
        margin: 0;
        line-height: 1;
    }

    .stat-label {
        font-size: 0.85rem;
        color: #475569;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-top: 0.5rem;
    }

    /* Reference card - Clear hierarchy */
    .reference-card {
        background: #FFFFFF;
        padding: 1.75rem;
        border-radius: 10px;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
        margin-bottom: 1.25rem;
        border-left: 5px solid #10B981;
        transition: all 0.2s;
    }

    .reference-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 6px 16px rgba(0, 0, 0, 0.12);
    }

    .reference-title {
        font-size: 1.15rem;
        font-weight: 700;
        color: #0F172A;
        margin-bottom: 0.75rem;
        line-height: 1.4;
    }

    .reference-meta {
        font-size: 0.95rem;
        color: #475569;
        font-weight: 500;
        line-height: 1.6;
    }

    .reference-context {
        font-size: 0.9rem;
        color: #334155;
        margin-top: 0.75rem;
        padding: 0.875rem;
        background: #F1F5F9;
        border-radius: 6px;
        border-left: 3px solid #CBD5E1;
        line-height: 1.6;
    }

    /* Badge styling - Bold colors with dark text */
    .badge {
        display: inline-block;
        padding: 0.4rem 0.9rem;
        border-radius: 16px;
        font-size: 0.75rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin: 0.2rem;
    }

    .badge-circular {
        background: #3B82F6;
        color: #FFFFFF;
    }

    .badge-regulation {
        background: #F59E0B;
        color: #FFFFFF;
    }

    .badge-act {
        background: #10B981;
        color: #FFFFFF;
    }

    .badge-section {
        background: #8B5CF6;
        color: #FFFFFF;
    }

    .badge-master_circular {
        background: #F97316;
        color: #FFFFFF;
    }

    .confidence-high {
        color: #047857;
        font-weight: 700;
    }

    .confidence-medium {
        color: #D97706;
        font-weight: 700;
    }

    .confidence-low {
        color: #DC2626;
        font-weight: 700;
    }

    /* Info boxes - Clear backgrounds */
    .info-box {
        background: #EFF6FF;
        border-left: 5px solid #2563EB;
        padding: 1.25rem;
        border-radius: 8px;
        margin: 1rem 0;
        color: #1E40AF;
        font-weight: 500;
    }

    .info-box strong {
        color: #1E3A8A;
        font-weight: 700;
    }

    .success-box {
        background: #D1FAE5;
        border-left: 5px solid #10B981;
        padding: 1.25rem;
        border-radius: 8px;
        margin: 1rem 0;
        color: #047857;
        font-weight: 500;
    }

    /* Button styling - Bold and clickable */
    .stButton>button {
        background: linear-gradient(135deg, #1E40AF 0%, #3B82F6 100%);
        color: #FFFFFF;
        font-weight: 700;
        font-size: 1.05rem;
        border: none;
        padding: 0.875rem 2.5rem;
        border-radius: 10px;
        transition: all 0.2s;
        box-shadow: 0 4px 12px rgba(37, 99, 235, 0.3);
    }

    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(37, 99, 235, 0.4);
    }

    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    /* Ensure all text has good contrast */
    .stMarkdown {
        color: #0F172A;
    }

    h1, h2, h3, h4, h5, h6 {
        color: #0F172A !important;
        font-weight: 700 !important;
    }

    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background: #F8FAFC !important;
    }

    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
        color: #0F172A !important;
    }

    /* File uploader */
    [data-testid="stFileUploader"] {
        background: #FFFFFF !important;
        border: 2px dashed #CBD5E1 !important;
        border-radius: 10px !important;
        padding: 1rem !important;
    }

    /* Dropdown and inputs */
    .stSelectbox, .stSlider {
        color: #0F172A !important;
    }

    /* Success/Error messages */
    .stSuccess {
        background: #D1FAE5 !important;
        color: #047857 !important;
        border-left: 5px solid #10B981 !important;
    }

    .stError {
        background: #FEE2E2 !important;
        color: #DC2626 !important;
        border-left: 5px solid #EF4444 !important;
    }

    /* Metrics */
    [data-testid="stMetricValue"] {
        color: #0F172A !important;
        font-size: 2rem !important;
        font-weight: 800 !important;
    }

    [data-testid="stMetricLabel"] {
        color: #475569 !important;
        font-weight: 600 !important;
    }

    /* Info messages */
    .stInfo {
        background: #EFF6FF !important;
        color: #1E40AF !important;
        border-left: 5px solid #2563EB !important;
    }
</style>
""", unsafe_allow_html=True)

# Header
st.markdown("""
<div class="main-header">
    <h1 class="main-title">📄 SEBI Reference Extraction Agent</h1>
    <p class="main-subtitle">AI-Powered Document Reference Analysis for Regulatory Compliance</p>
</div>
""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.markdown("<h3 style='color: #0F172A; font-weight: 700;'>⚙️ Configuration</h3>", unsafe_allow_html=True)

    # Model selection
    model_provider = st.selectbox(
        "Select LLM Provider",
        ["gemini-3-flash", "gemini-3.1-pro", "claude-sonnet-3-5"],
        help="Choose the language model for extraction"
    )

    confidence_threshold = st.slider(
        "Confidence Threshold",
        min_value=0.0,
        max_value=1.0,
        value=0.7,
        step=0.05,
        help="Minimum confidence score to include references"
    )

    st.markdown("---")

    st.markdown("""
    <div style="background: #F8FAFC; padding: 1.25rem; border-radius: 8px; border-left: 4px solid #2563EB;">
        <h3 style="color: #0F172A; margin-top: 0;">📊 About This Demo</h3>
        <p style="color: #334155; font-size: 0.95rem; line-height: 1.6;">
            This agent extracts references from SEBI regulatory circulars using state-of-the-art LLM analysis (Gemini 3 / Claude 3.5).
        </p>
        <p style="color: #0F172A; font-weight: 600; margin-bottom: 0.5rem;">Features:</p>
        <ul style="color: #334155; font-size: 0.9rem;">
            <li>Extracts 6 reference types</li>
            <li>Page number tracking</li>
            <li>Confidence scoring</li>
            <li>JSON structured output</li>
            <li>Multi-model support</li>
        </ul>
        <p style="color: #475569; font-size: 0.85rem; margin-top: 1rem; margin-bottom: 0;">
            <strong style="color: #0F172A;">Built for:</strong> Hyde AI Builder Assessment<br>
            <strong style="color: #0F172A;">Author:</strong> Rushi Chavda
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    # Stats
    # Dynamic performance metrics based on selected model
    if model_provider.startswith("gemini-3"):
        cost_display = "$0.00 (Free)" if "flash" in model_provider else "$0.02-0.03"
        speed_display = "10-12s" if "flash" in model_provider else "15-20s"
    else:
        cost_display = "$0.02-0.03"
        speed_display = "12-15s"

    st.markdown(f"""
    <div style="background: #F8FAFC; padding: 1rem; border-radius: 8px; border-left: 4px solid #10B981;">
        <h3 style="color: #0F172A; margin-top: 0; font-size: 1.1rem;">📈 Performance Metrics</h3>
        <div style="margin: 0.75rem 0;">
            <p style="color: #047857; font-size: 1.5rem; font-weight: 700; margin: 0;">~95%</p>
            <p style="color: #475569; font-size: 0.85rem; margin: 0;">Expected Confidence</p>
        </div>
        <div style="margin: 0.75rem 0;">
            <p style="color: #0F172A; font-size: 1.25rem; font-weight: 700; margin: 0;">{speed_display}</p>
            <p style="color: #475569; font-size: 0.85rem; margin: 0;">Processing Speed</p>
        </div>
        <div style="margin: 0.75rem 0;">
            <p style="color: #0F172A; font-size: 1.25rem; font-weight: 700; margin: 0;">{cost_display}</p>
            <p style="color: #475569; font-size: 0.85rem; margin: 0;">Est. Cost per Doc</p>
        </div>
    </div>
    """, unsafe_allow_html=True)

# Main content
col1, col2 = st.columns([2, 1])

with col1:
    st.markdown("""
    <div style="background: linear-gradient(135deg, #EFF6FF 0%, #DBEAFE 100%); padding: 1rem 1.5rem; border-radius: 10px; margin-bottom: 1rem; border-left: 5px solid #2563EB;">
        <h3 style='color: #1E40AF; font-weight: 700; margin: 0;'>📤 Upload SEBI Circular</h3>
    </div>
    """, unsafe_allow_html=True)

    uploaded_file = st.file_uploader(
        "Choose a PDF file",
        type=['pdf'],
        help="Upload a SEBI circular PDF for reference extraction"
    )

    if uploaded_file is not None:
        st.markdown(f"""
        <div class="info-box">
            <strong>📁 File Selected:</strong> {uploaded_file.name}<br>
            <strong>📦 Size:</strong> {uploaded_file.size / 1024:.1f} KB
        </div>
        """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div style="background: #F8FAFC; padding: 1.25rem; border-radius: 10px; border: 2px solid #E2E8F0;">
        <h3 style="color: #0F172A; margin-top: 0; font-size: 1.15rem;">🎯 Reference Types</h3>
        <div style="line-height: 2.5;">
            <span class="badge badge-circular">Circular</span><br>
            <span class="badge badge-regulation">Regulation</span><br>
            <span class="badge badge-act">Act</span><br>
            <span class="badge badge-section">Section</span><br>
            <span class="badge badge-master_circular">Master Circular</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

# Process button
if uploaded_file is not None:
    if st.button("🚀 Extract References", use_container_width=True):

        # Save uploaded file temporarily
        temp_path = f"temp_{uploaded_file.name}"
        with open(temp_path, "wb") as f:
            f.write(uploaded_file.getbuffer())

        # Initialize agent
        with st.spinner("🔄 Initializing agent..."):
            try:
                # Update config with selected model
                import os
                os.environ['MODEL_PROVIDER'] = model_provider
                os.environ['CONFIDENCE_THRESHOLD'] = str(confidence_threshold)

                agent = SEBIReferenceAgent()
                st.success("✓ Agent initialized successfully!")
            except Exception as e:
                st.error(f"❌ Error initializing agent: {str(e)}")
                st.stop()

        # Process PDF
        with st.spinner("📖 Processing PDF and extracting references..."):
            progress_bar = st.progress(0)

            try:
                progress_bar.progress(25)
                time.sleep(0.5)

                # Process the circular
                output = agent.process_circular(temp_path)

                progress_bar.progress(100)
                time.sleep(0.3)

                st.success("✓ Extraction complete!")

                # Clean up temp file
                Path(temp_path).unlink()

            except Exception as e:
                st.error(f"❌ Error processing PDF: {str(e)}")
                Path(temp_path).unlink(missing_ok=True)
                st.stop()

        # Display results
        st.markdown("---")
        st.markdown("""
        <div style="background: linear-gradient(135deg, #ECFDF5 0%, #D1FAE5 100%); padding: 1.5rem 2rem; border-radius: 12px; margin: 2rem 0 1.5rem 0; border-left: 6px solid #10B981; box-shadow: 0 4px 6px rgba(16, 185, 129, 0.1);">
            <h2 style='color: #047857; font-weight: 800; margin: 0; font-size: 1.75rem;'>📊 Extraction Results</h2>
        </div>
        """, unsafe_allow_html=True)

        # Summary statistics
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.markdown(f"""
            <div class="stat-card">
                <p class="stat-label">Total References</p>
                <p class="stat-value">{output.statistics.total_references}</p>
            </div>
            """, unsafe_allow_html=True)

        with col2:
            st.markdown(f"""
            <div class="stat-card">
                <p class="stat-label">Avg Confidence</p>
                <p class="stat-value">{output.statistics.average_confidence:.0%}</p>
            </div>
            """, unsafe_allow_html=True)

        with col3:
            st.markdown(f"""
            <div class="stat-card">
                <p class="stat-label">Pages Scanned</p>
                <p class="stat-value">{output.circular_metadata.total_pages}</p>
            </div>
            """, unsafe_allow_html=True)

        with col4:
            st.markdown(f"""
            <div class="stat-card">
                <p class="stat-label">Processing Time</p>
                <p class="stat-value">{output.circular_metadata.processing_time_seconds:.1f}s</p>
            </div>
            """, unsafe_allow_html=True)

        # References by type
        st.markdown("""
        <div style="background: #F8FAFC; padding: 1rem 1.5rem; border-radius: 8px; margin: 1.5rem 0 1rem 0; border-left: 4px solid #6366F1;">
            <h3 style='color: #4338CA; font-weight: 700; margin: 0;'>📑 References by Type</h3>
        </div>
        """, unsafe_allow_html=True)

        if output.statistics.references_by_type:
            cols = st.columns(len(output.statistics.references_by_type))
            for idx, (ref_type, count) in enumerate(output.statistics.references_by_type.items()):
                with cols[idx]:
                    st.metric(ref_type.replace('_', ' ').title(), count)

        # Detailed references
        st.markdown("""
        <div style="background: #F8FAFC; padding: 1rem 1.5rem; border-radius: 8px; margin: 1.5rem 0 1rem 0; border-left: 4px solid #2563EB;">
            <h3 style='color: #1E40AF; font-weight: 700; margin: 0;'>📚 Extracted References</h3>
        </div>
        """, unsafe_allow_html=True)

        if output.references:
            for ref in output.references:
                # Determine confidence class
                conf_class = "confidence-high" if ref.confidence >= 0.9 else "confidence-medium" if ref.confidence >= 0.7 else "confidence-low"

                st.markdown(f"""
                <div class="reference-card">
                    <div class="reference-title">
                        {ref.title}
                    </div>
                    <div class="reference-meta">
                        <span class="badge badge-{ref.reference_type}">{ref.reference_type.replace('_', ' ').title()}</span>
                        &nbsp;•&nbsp;
                        <strong style="color: #0F172A;">Page:</strong> {ref.page_number}
                        &nbsp;•&nbsp;
                        <strong style="color: #0F172A;">Confidence:</strong> <span class="{conf_class}">{ref.confidence:.0%}</span>
                    </div>
                    <div class="reference-context">
                        <strong style="color: #0F172A;">Context:</strong> {ref.context[:200]}{'...' if len(ref.context) > 200 else ''}
                    </div>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("No references found in this circular.")

        # Download results
        st.markdown("---")
        st.markdown("""
        <div style="background: linear-gradient(135deg, #FEF3C7 0%, #FDE68A 100%); padding: 1rem 1.5rem; border-radius: 8px; margin: 1.5rem 0 1rem 0; border-left: 4px solid #F59E0B;">
            <h3 style='color: #D97706; font-weight: 700; margin: 0;'>💾 Download Results</h3>
        </div>
        """, unsafe_allow_html=True)

        col1, col2 = st.columns(2)

        with col1:
            # JSON download
            json_output = json.dumps(output.model_dump(), indent=2, default=str)
            st.download_button(
                label="📥 Download JSON",
                data=json_output,
                file_name=f"{uploaded_file.name.replace('.pdf', '')}_references.json",
                mime="application/json",
                use_container_width=True
            )

        with col2:
            # Metadata info
            st.info(f"""
            **Model Used:** {output.circular_metadata.model_used}
            **Cost:** ${output.circular_metadata.estimated_cost_usd:.4f}
            **Processed:** {output.circular_metadata.processing_date.strftime('%Y-%m-%d %H:%M:%S')}
            """)

else:
    # Instructions when no file uploaded
    st.markdown("""
    <div style="background: #EFF6FF; border-left: 5px solid #2563EB; padding: 1.5rem; border-radius: 10px; margin: 1rem 0;">
        <h3 style="color: #1E40AF; margin-top: 0; font-size: 1.5rem;">👋 Welcome!</h3>
        <p style="color: #1E40AF; font-size: 1.05rem; font-weight: 500;">Upload a SEBI circular PDF to extract document references automatically.</p>
        <br>
        <strong style="color: #1E3A8A; font-size: 1.05rem;">This demo showcases:</strong>
        <ul style="color: #1E40AF; font-size: 0.95rem; line-height: 1.8; margin-top: 0.5rem;">
            <li>Automatic reference extraction from PDF circulars</li>
            <li>Classification of reference types (Circulars, Regulations, Acts, etc.)</li>
            <li>Page number tracking for each reference</li>
            <li>Confidence scoring for extraction quality</li>
            <li>Structured JSON output for downstream processing</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

    # Sample results preview
    st.markdown("""
    <div style="background: #F8FAFC; padding: 1rem 1.5rem; border-radius: 8px; margin: 1.5rem 0 1rem 0; border-left: 4px solid #8B5CF6;">
        <h3 style='color: #6B21A8; font-weight: 700; margin: 0;'>📋 Sample Output Preview</h3>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="reference-card">
        <div class="reference-title">
            SEBI (Alternative Investment Funds) Regulations, 2012
        </div>
        <div class="reference-meta">
            <span class="badge badge-regulation">Regulation</span>
            &nbsp;•&nbsp;
            <strong style="color: #0F172A;">Page:</strong> 1
            &nbsp;•&nbsp;
            <strong style="color: #0F172A;">Confidence:</strong> <span class="confidence-high">98%</span>
        </div>
        <div class="reference-context">
            <strong style="color: #0F172A;">Context:</strong> Securities and Exchange Board of India (Alternative Investment Funds) Regulations, 2012 ('AIF Regulations'), have been amended...
        </div>
    </div>
    """, unsafe_allow_html=True)

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #475569; font-size: 0.95rem; padding: 2rem 0; background: #F8FAFC; border-radius: 8px; margin-top: 2rem;">
    <strong style="color: #0F172A; font-size: 1.05rem;">SEBI Reference Extraction Agent</strong><br>
    <span style="color: #64748B;">Built for Hyde AI Builder Assessment</span><br>
    <span style="color: #64748B;">Author: Rushi Chavda | February 2026</span>
</div>
""", unsafe_allow_html=True)
