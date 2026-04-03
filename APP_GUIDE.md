# ResearchMind - Phase 9: Streamlit Frontend

## 🚀 Quick Start

### Run the Application

```bash
cd d:\web\researcher\researchmind
streamlit run app.py
```

The app will open at: **http://localhost:8501**

---

## 📱 Feature Tour

### 1. **Research Topic Input** 
   - Enter any research topic (e.g., "Chain of Thought Prompting in Large Language Models")
   - Minimum 3 characters required
   - Button enables automatically

### 2. **Pipeline Execution Status**
   - Live progress indicators for all 7 agents:
     - 🎯 Planner - Generate search queries
     - 🔍 Search - Find papers (Tavily + ArXiv)
     - ✓ Validator - Score and rank sources
     - 📄 Extractor - Extract key data
     - 📊 Synthesizer - Create report
     - ⚠️ Contradiction - Detect conflicts
     - 🔎 Gap Identifier - Find gaps
     - 💾 Export - Save results

### 3. **Results Display (3 Tabs)**

#### Tab 1: 📄 Report
   - Full Markdown research report
   - Directly rendered with citations
   - Formatted for reading

#### Tab 2: 🔍 Pipeline Details
   - **Overview Metrics:**
     - Raw Results Found
     - Validated Sources
     - Extracted Data
     - Contradictions Detected
     - Research Gaps Identified
   
   - **Top 5 Validated Sources Table**
     - Rank, Title, Score, Type
   
   - **Detected Contradictions**
     - Expandable sections showing conflicts
   
   - **Research Gaps by Priority**
     - 🔴 High Priority
     - 🟡 Medium Priority
     - 🟢 Low Priority
     - Shows suggested directions for each gap

#### Tab 3: 📥 Download
   - Download Markdown report
   - Download PDF report (auto-converted)
   - Export pipeline state as JSON
   - Report details and metadata

---

## ⚙️ Configuration

### Sidebar
- **Pipeline Configuration:** All 7 agents listed
- **Models:** Shows which Gemini 2.5 models are used
- **Live Stats:** Real-time metrics from completed pipeline

### Session Management
- Uses Streamlit session state to persist results
- Results stay loaded until page refresh
- Can run multiple analyses in one session

---

## 🎨 UI/UX Features

### Visual Design
- Clean, professional interface
- Color-coded priority badges (red/orange/green)
- Responsive columns and layout
- Expandable sections for detailed view

### Status Indicators
- ✅ Completed stages
- 🔄 Running stages
- 📊 Summary metrics
- ℹ️ Informational messages

### Download Options
- Direct Markdown download
- Automatic PDF conversion
- JSON state export
- Configurable filenames with topic slug

---

## 🔧 Troubleshooting

### Port Already in Use
```bash
streamlit run app.py --server.port 8502
```

### Clear Cache
```bash
streamlit cache clear
```

### Verbose Logging
```bash
streamlit run app.py --logger.level=debug
```

### API Key Issues
- Make sure GOOGLE_API_KEY is set in `.env`
- Check that your API key has access to:
  - `gemini-2.5-flash`
  - `gemini-2.5-flash-lite`

---

## 📊 Data Flow

```
User Input (Topic)
    ↓
[Run Pipeline Button]
    ↓
[7-Stage Execution]
    ├→ Planner (search queries)
    ├→ Search (34+ papers)
    ├→ Validator (top 5 sources)
    ├→ Extractor (key data)
    ├→ Synthesizer (report)
    ├→ Contradiction (conflicts)
    ├→ Gap Identifier (gaps)
    └→ Export (MD + PDF)
    ↓
[Display Results]
    ├→ Report tab
    ├→ Details tab
    └→ Download tab
```

---

## 💾 Output Files

Generated reports saved to: `d:\web\researcher\researchmind\outputs\`

**Format:** `research-synthesis-{topic-slug}.{ext}`

Examples:
- `research-synthesis-chain-of-thought-prompting.md`
- `research-synthesis-chain-of-thought-prompting.pdf`

---

## 🚀 Next Steps (Future Enhancements)

- [ ] Report caching/history
- [ ] Batch processing (multiple topics)
- [ ] Advanced filtering options
- [ ] Interactive knowledge graph visualization
- [ ] Dark mode toggle
- [ ] Export to multiple formats (HTML, DOCX)
- [ ] Bookmark favorite reports
- [ ] Team collaboration features

---

## 📝 Implementation Details

### Frontend Stack
- **Streamlit** 1.56.0 - Web framework
- **Python** 3.14+ - Backend
- **reportlab** - PDF generation
- **Markdown** - Report rendering

### Backend Integration
- Imports `run_pipeline()` from `main.py`
- Uses `PipelineState` schema for type safety
- Calls `markdown_to_pdf()` for report conversion
- Session state for result persistence

### Performance
- Typical execution: **2-3 minutes** for full pipeline
- Parallel search queries across multiple sources
- PDF downloads cached in memory
- No database required

---

## 🔐 Security Notes

- Never commit `.env` with real API keys
- Validate user input (minimum 3 chars)
- PDFs generated in-memory (not stored)
- All results are session-local

---

## 📞 Support

See main README.md for comprehensive documentation and Phase overview.

**Status:** Phase 9 ✅ COMPLETE - Streamlit Frontend Operational
