"""
ResearchMind - Streamlit Frontend
Phase 9: Interactive web interface for the research pipeline

Run with: streamlit run app.py
"""

import streamlit as st
import os
from pathlib import Path
from io import BytesIO
import logging

# Configure page
st.set_page_config(
    page_title="ResearchMind - AI Research Pipeline",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Configure logging
logging.basicConfig(level=logging.WARNING)

# Import pipeline
from main import run_pipeline
from utils.report_exporter import markdown_to_pdf
from models.schemas import PipelineState

# Add custom CSS
st.markdown("""
    <style>
    /* Hide sidebar */
    [data-testid="stSidebarNav"] {
        display: none;
    }
    
    .main {
        padding-top: 0.5rem;
    }
    
    /* Navbar styling */
    .navbar {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem 2rem;
        border-radius: 8px;
        margin-bottom: 2rem;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        color: white;
    }
    
    .navbar-title {
        font-size: 2rem;
        font-weight: 700;
        margin: 0;
        background: linear-gradient(135deg, #fff 0%, #e8e8ff 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    
    .navbar-subtitle {
        font-size: 0.95rem;
        margin: 0.5rem 0 0 0;
        opacity: 0.95;
    }
    
    /* Input section styling */
    .search-container {
        background: white;
        padding: 2rem;
        border-radius: 8px;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
        margin-bottom: 2rem;
    }
    
    .stTabs [data-baseweb="tab-list"] button {
        font-size: 15px;
        font-weight: 500;
    }
    
    .metric-card {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #f0f2f6;
        margin: 0.5rem 0;
    }
    
    /* Results section */
    .results-header {
        font-size: 1.8rem;
        font-weight: 700;
        margin-bottom: 1.5rem;
        color: #667eea;
    }
    
    /* Hide footer */
    footer {
        display: none !important;
    }
    
    /* Remove dividers */
    .stDivider {
        margin: 1.5rem 0;
    }
    </style>
""", unsafe_allow_html=True)

# Session state initialization
if "pipeline_result" not in st.session_state:
    st.session_state.pipeline_result = None
if "topic_input" not in st.session_state:
    st.session_state.topic_input = ""
if "running" not in st.session_state:
    st.session_state.running = False


def format_timestamp(timestamp_str):
    """Format timestamp for display."""
    if not timestamp_str:
        return "N/A"
    return str(timestamp_str)[:19]


def create_download_filename(topic: str, extension: str) -> str:
    """Create a sanitized filename from topic."""
    slug = topic.lower().replace(" ", "-")[:50]
    slug = "".join(c for c in slug if c.isalnum() or c == "-")
    return f"research-synthesis-{slug}.{extension}"


# Header - Professional Navbar
st.markdown(
    """
    <div class="navbar">
        <h1 class="navbar-title">🔬 ResearchMind</h1>
        <p class="navbar-subtitle">AI-Powered Autonomous Research Synthesis Pipeline</p>
    </div>
    """,
    unsafe_allow_html=True
)

# Input Section
st.markdown('<div class="search-container">', unsafe_allow_html=True)

col1, col2 = st.columns([6, 1])

with col1:
    topic = st.text_input(
        "Research Topic",
        placeholder="Enter a research topic and press Enter to start synthesis...",
        label_visibility="collapsed",
        key="topic_input"
    )

with col2:
    st.markdown("<div style='height: 2.5rem;'></div>", unsafe_allow_html=True)

st.markdown('</div>', unsafe_allow_html=True)

# Auto-run pipeline when topic is entered
if topic and len(topic) >= 3 and not st.session_state.running:
    st.session_state.running = True
    
    # Create container for status updates
    status_container = st.container()
    
    with status_container:
        # Show 8-stage progress
        stages = [
            ("🎯 Planner", "Generating search queries..."),
            ("🔍 Search", "Finding relevant papers..."),
            ("✓ Validator", "Scoring and ranking sources..."),
            ("📄 Extractor", "Extracting data from PDFs..."),
            ("📊 Synthesizer", "Creating comprehensive report..."),
            ("⚠️ Contradiction", "Detecting conflicting claims..."),
            ("🔎 Gap Identifier", "Identifying research gaps..."),
            ("💾 Export", "Saving results..."),
        ]
        
        pipeline_status = {}
        
        # Initialize status placeholders
        for stage_name, stage_desc in stages:
            with st.status(stage_name, expanded=True) as status_obj:
                st.write(stage_desc)
                pipeline_status[stage_name] = (status_obj, stage_desc)
        
        # Run pipeline with spinner
        try:
            with st.spinner("🔄 Executing research pipeline..."):
                result = run_pipeline(topic)
                st.session_state.pipeline_result = result
                
                # Update status for each stage
                for stage_name, (status_obj, _) in pipeline_status.items():
                    status_obj.update(
                        label=stage_name + " ✅",
                        state="complete",
                        expanded=False
                    )
                
            st.success("✨ Pipeline completed successfully!")
            
        except Exception as e:
            st.error(f"❌ Pipeline failed: {str(e)}")
            st.info("Check your API key and ensure you have internet connectivity.")
        
        st.session_state.running = False

# Display results if available
if st.session_state.pipeline_result:
    result = st.session_state.pipeline_result
    
    st.markdown("<hr style='margin: 2rem 0;'>", unsafe_allow_html=True)
    st.markdown("<h2 class='results-header'>📊 Results & Analysis</h2>", unsafe_allow_html=True)
    
    # Create tabs for different views
    tab1, tab2, tab3 = st.tabs(["📄 Report", "🔍 Pipeline Details", "📥 Download"])
    
    # TAB 1: Report Display
    with tab1:
        if result.report_markdown:
            st.markdown(result.report_markdown)
        else:
            st.warning("No report generated. Check pipeline logs.")
    
    # TAB 2: Pipeline Details
    with tab2:
        # Overview metrics
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            st.metric(
                "Raw Results",
                len(result.raw_results) if result.raw_results else 0
            )
        
        with col2:
            st.metric(
                "Validated Sources",
                len(result.validated_sources) if result.validated_sources else 0
            )
        
        with col3:
            st.metric(
                "Extracted Data",
                len(result.extracts) if result.extracts else 0
            )
        
        with col4:
            st.metric(
                "Contradictions",
                len(result.contradictions) if result.contradictions else 0
            )
        
        with col5:
            st.metric(
                "Research Gaps",
                len(result.gaps) if result.gaps else 0
            )
        
        st.divider()
        
        # Validated Sources Table
        if result.validated_sources:
            st.subheader("⭐ Top Validated Sources")
            
            # Prepare table data
            sources_data = []
            for i, source in enumerate(result.validated_sources[:5], 1):
                sources_data.append({
                    "Rank": i,
                    "Title": source.title[:60] + "..." if len(source.title) > 60 else source.title,
                    "Score": f"{float(source.final_score):.3f}",
                    "Type": source.source_type.upper() if hasattr(source, 'source_type') else "Academic"
                })
            
            st.dataframe(sources_data, width="stretch")
        
        st.divider()
        
        # Contradictions
        if result.contradictions and len(result.contradictions) > 0:
            st.subheader("⚠️ Detected Contradictions")
            
            for i, contradiction in enumerate(result.contradictions, 1):
                with st.expander(
                    f"Conflict #{i}: {contradiction.source_a[:40]}... vs {contradiction.source_b[:40]}...",
                    expanded=False
                ):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.write("**Source A:**")
                        st.caption(contradiction.source_a)
                        if hasattr(contradiction, 'conflict_description'):
                            st.write("**Conflict:**")
                            st.write(contradiction.conflict_description[:200])
                    
                    with col2:
                        st.write("**Source B:**")
                        st.caption(contradiction.source_b)
                        if hasattr(contradiction, 'resolution'):
                            st.write("**Note:**")
                            st.write(contradiction.resolution[:200] if contradiction.resolution else "N/A")
        else:
            st.info("✅ No contradictions detected between sources.")
        
        st.divider()
        
        # Research Gaps
        if result.gaps and len(result.gaps) > 0:
            st.subheader("🔎 Identified Research Gaps")
            
            # Group gaps by priority
            high_priority = [g for g in result.gaps if g.priority == "high"]
            medium_priority = [g for g in result.gaps if g.priority == "medium"]
            low_priority = [g for g in result.gaps if g.priority == "low"]
            
            # Display high priority gaps
            if high_priority:
                st.write("**HIGH PRIORITY** 🔴")
                for gap in high_priority:
                    with st.expander(gap.title[:70], expanded=True):
                        st.write(gap.title)
                        if hasattr(gap, 'description'):
                            st.write(gap.description)
                        if hasattr(gap, 'suggested_direction'):
                            st.info(f"**Suggested Direction:** {gap.suggested_direction}")
            
            # Display medium priority gaps
            if medium_priority:
                st.write("**MEDIUM PRIORITY** 🟡")
                for gap in medium_priority:
                    with st.expander(gap.title[:70]):
                        st.write(gap.title)
                        if hasattr(gap, 'description'):
                            st.write(gap.description)
                        if hasattr(gap, 'suggested_direction'):
                            st.info(f"**Suggested Direction:** {gap.suggested_direction}")
            
            # Display low priority gaps
            if low_priority:
                st.write("**LOW PRIORITY** 🟢")
                for gap in low_priority:
                    with st.expander(gap.title[:70]):
                        st.write(gap.title)
                        if hasattr(gap, 'description'):
                            st.write(gap.description)
                        if hasattr(gap, 'suggested_direction'):
                            st.info(f"**Suggested Direction:** {gap.suggested_direction}")
        else:
            st.info("📊 No research gaps identified.")
    
    # TAB 3: Download
    with tab3:
        st.subheader("📥 Export Results")
        
        col1, col2 = st.columns(2)
        
        # Markdown download
        with col1:
            if result.report_markdown:
                st.download_button(
                    label="📥 Download Markdown Report",
                    data=result.report_markdown,
                    file_name=create_download_filename(result.topic, "md"),
                    mime="text/markdown",
                    width="stretch"
                )
            else:
                st.warning("No Markdown report available")
        
        # PDF download
        with col2:
            if result.report_markdown:
                try:
                    # Generate PDF from markdown
                    topic_slug = result.topic.lower().replace(" ", "-")[:50]
                    topic_slug = "".join(c for c in topic_slug if c.isalnum() or c == "-")
                    pdf_path = markdown_to_pdf(result.report_markdown, topic_slug)
                    with open(pdf_path, "rb") as f:
                        pdf_bytes = f.read()
                    
                    st.download_button(
                        label="📥 Download PDF Report",
                        data=pdf_bytes,
                        file_name=create_download_filename(result.topic, "pdf"),
                        mime="application/pdf",
                        width="stretch"
                    )
                except Exception as e:
                    st.warning(f"Could not generate PDF: {str(e)}")
            else:
                st.warning("No PDF available")
        
        st.divider()
        
        st.subheader("📋 Report Details")
        
        details_col1, details_col2, details_col3 = st.columns(3)
        
        with details_col1:
            st.metric("Report Length", f"{len(result.report_markdown) if result.report_markdown else 0} chars")
        
        with details_col2:
            st.metric("Topic", result.topic[:40])
        
        with details_col3:
            st.metric("Final Stage", result.current_stage if result.current_stage else "N/A")
        
        st.divider()
        
        # Raw JSON export (advanced)
        with st.expander("🔧 Advanced - Export Raw State (JSON)"):
            import json
            
            # Create a serializable version of the state
            state_dict = {
                "topic": result.topic,
                "stage": result.current_stage,
                "raw_results_count": len(result.raw_results) if result.raw_results else 0,
                "validated_count": len(result.validated_sources) if result.validated_sources else 0,
                "extracts_count": len(result.extracts) if result.extracts else 0,
                "contradictions_count": len(result.contradictions) if result.contradictions else 0,
                "gaps_count": len(result.gaps) if result.gaps else 0,
            }
            
            st.json(state_dict)
            
            st.download_button(
                label="📥 Download State JSON",
                data=json.dumps(state_dict, indent=2),
                file_name=create_download_filename(result.topic, "json"),
                mime="application/json",
                width="stretch"
            )

