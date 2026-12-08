import streamlit as st
from google import genai
from google.genai import types
from PyPDF2 import PdfReader
from fpdf import FPDF
from datetime import datetime
import importlib.metadata
import random
import re
import requests

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="BCS Research Review Portal", 
    page_icon="🏫", 
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- CUSTOM CSS: POSITIVE GREEN DOWNLOAD BUTTON ---
st.markdown("""
    <style>
    div.stDownloadButton > button {
        background-color: #2e7d32 !important;
        color: #ffffff !important;
        border: 1px solid #1b5e20 !important;
        font-weight: 600 !important;
    }
    div.stDownloadButton > button:hover {
        background-color: #1b5e20 !important;
        color: #ffffff !important;
        border: 1px solid #144318 !important;
    }
    </style>
""", unsafe_allow_html=True)

# ==========================================
# 🛑 ADMIN SECTION: DISTRICT STANDARDS LIVE FETCH
# ==========================================
@st.cache_data(ttl=3600)
def get_live_standards():
    try:
        doc_url = "https://docs.google.com/document/d/17MidI3WAEx97bgsHql8r5L3s_-oK2Ackx2L8Dw3LQzg/export?format=txt"
        response = requests.get(doc_url)
        response.raise_for_status() 
        return response.text
    except Exception as e:
        return f"Error loading standards: {e}. Please ensure the Google Doc is set to 'Anyone with the link can view'."

DISTRICT_STANDARDS_TEXT = get_live_standards()
# ==========================================
# END ADMIN SECTION
# ==========================================

# --- SIDEBAR: GLOBAL SETTINGS ---
with st.sidebar:
    st.header("⚙️ Configuration")

    # 1. THE MODE SELECTOR
    st.subheader("👥 Select User Mode")
    user_mode = st.radio(
        "Who are you?",
        ["AP Research Student", "External / Higher Ed Researcher"],
        captions=["For BCS High School Students", "For University/PhD Proposals"]
    )
    
    st.markdown("---")

    # 2. PRIVACY NOTICE
    st.warning("🔒 **Privacy:** Do not upload files containing real participant names or PII.")

    # 3. APP UPDATES
    with st.expander("🆕 App Updates (v4.3)"):
        st.markdown("""
        **Latest Improvements:**
        * 🪪 **Researcher Identification on Certificate:** The PDF clearance certificate now displays the researcher's name, school/institution, and screened filenames.
        * ✨ **Cleaner Pass Results:** Passing proposals display a concise Compliance Summary instead of unnecessary action steps.
        * 🟢 **Positive-Color Certificate Button:** Styled the PDF clearance download button in emerald green to match the Passed status.
        * ⚡ **Upgraded AI Engine:** Powered by `google-genai` and active Gemini models.
        """)

    # 4. FILE NAMING GUIDE
    with st.expander("📂 File Naming Standards"):
        st.info("💡 **Pro Tip for a Fast Pass:** The AI looks for *explicit* alignment. Don't just imply you will be safe; clearly state: *'In accordance with Policy 6.4001, I will...'*")
        
        if user_mode == "AP Research Student":
            st.markdown("""
            **⚠️ GOOGLE DOCS USERS:**
            Please name your Google Doc using this format **before** downloading as PDF.
            
            **Required Format:**
            `Last name, First name - [Document Type]`
            
            **Copy/Paste Templates:**
            * `Smith, John - Research Proposal`
            * `McCall, Debbie - Survey - Interview Questions`
            * `Wolfe-Miller, LaDonna - Parent Permission Form`
            * `Jones, Tommy - Principal-District Permission Forms`
            """)
        else:
            st.markdown("""
            **For External Review:**
            Please include your Name, Institution, and Year:
            
            * `Lastname_Institution_Proposal_2027.pdf`
            * `Lastname_Institution_Instruments_2027.pdf`
            """)

    # 5. RESOURCES
    with st.expander("📚 Helpful Resources"):
        exemplar_link = "https://drive.google.com/drive/folders/PASTE_YOUR_GOOGLE_DRIVE_LINK_HERE" 
        policy_link = "https://tsbanet-my.sharepoint.com/:w:/g/personal/policy_tsba_net/IQBC2qP4HLINS4bE_uYSfCoTAfRZQl550nGkjSwQjwB0-KM?rtime=Un5aaupo3kg"
        procedures_link = "https://docs.google.com/document/d/17MidI3WAEx97bgsHql8r5L3s_-oK2Ackx2L8Dw3LQzg/edit?tab=t.0"

        st.markdown(f"""
        **Essential Documents:**
        * [📜 **Board Policy 6.4001**]({policy_link})
        * [📋 **BCS Research Procedures**]({procedures_link})
        * [🏆 **Model Proposal Examples**]({exemplar_link})
        """)
    
    st.markdown("---")
    
    # 6. KEY MANAGEMENT
    api_key = None
    if "DISTRICT_KEYS" in st.secrets:
        key_pool = st.secrets["DISTRICT_KEYS"]
        district_key = random.choice(key_pool)
        api_key = district_key
        st.success("✅ District License Active")
        if user_mode == "AP Research Student":
            with st.expander("🚀 Performance Boost (Use Your Own Key)"):
                st.info("Classroom blocked? Use your own free key to bypass the wait.")
                st.link_button("1. Get Free API Key ↗️", "https://aistudio.google.com/app/apikey")
                user_key = st.text_input("Paste your personal key:", type="password")
                if user_key:
                    api_key = user_key
                    st.success("✅ Using Personal Key")
    elif "GOOGLE_API_KEY" in st.secrets:
        api_key = st.secrets["GOOGLE_API_KEY"]
        st.success("✅ District License Active")
    else:
        st.markdown("### 🔑 Need an API Key?")
        st.info("System requires an API key.")
        st.link_button("1. Get Free API Key ↗️", "https://aistudio.google.com/app/apikey")
        api_key = st.text_input("Enter Google API Key", type="password")

    st.markdown("---")
    
    # 7. DIAGNOSTICS
    if user_mode == "AP Research Student":
        try:
            lib_ver = importlib.metadata.version("google-genai")
        except Exception:
            lib_ver = "Unknown"
        st.caption(f"⚙️ System Version: google-genai {lib_ver}")

# --- HELPER FUNCTION: ENHANCED PDF TEXT EXTRACTION ---
def extract_text(uploaded_file):
    try:
        reader = PdfReader(uploaded_file)
        text = ""
        for page in reader.pages:
            extracted = page.extract_text()
            if extracted:
                text += extracted + " " 
        clean_text = text.replace('\n', ' ')
        return clean_text
    except Exception as e:
        return f"Error reading PDF: {e}"

# --- HELPER FUNCTION: GENERATE APPROVAL CLEARANCE PDF ---
def sanitize_pdf_text(text):
    replacements = {
        "\u2014": "--", "\u2013": "-", "\u2018": "'", "\u2019": "'",
        "\u201c": '"', "\u201d": '"', "\u2022": "-", "\u2026": "..."
    }
    for orig, repl in replacements.items():
        text = text.replace(orig, repl)
    return text.encode("latin-1", "replace").decode("latin-1")

def generate_approval_pdf(mode, screen_date, researcher_name, researcher_org, file_list):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    # Header Banner (BCS Navy Blue)
    pdf.set_fill_color(24, 62, 108)
    pdf.rect(10, 10, 190, 26, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Arial", "B", 16)
    pdf.set_xy(10, 14)
    pdf.cell(190, 8, "BLOUNT COUNTY SCHOOLS", ln=True, align="C")
    pdf.set_font("Arial", "", 11)
    pdf.cell(190, 7, "Research Review Portal -- Pre-Screening Approval Certificate", ln=True, align="C")

    # Status & Researcher Identification Box (Positive Emerald Green Tint)
    pdf.set_fill_color(232, 245, 233)
    pdf.set_draw_color(46, 125, 50)
    pdf.rect(10, 42, 190, 38, style="DF")
    pdf.set_text_color(27, 94, 32)
    pdf.set_font("Arial", "B", 13)
    pdf.set_xy(14, 46)
    pdf.cell(182, 7, "PRE-SCREENING STATUS: PASSED", ln=True)

    pdf.set_text_color(20, 45, 25)
    pdf.set_font("Arial", "B", 10)
    pdf.set_x(14)
    pdf.cell(182, 6, f"Researcher: {sanitize_pdf_text(researcher_name)}", ln=True)
    pdf.set_x(14)
    pdf.cell(182, 6, f"School / Institution: {sanitize_pdf_text(researcher_org)}", ln=True)
    pdf.set_font("Arial", "", 10)
    pdf.set_x(14)
    pdf.cell(182, 6, f"Researcher Track: {sanitize_pdf_text(mode)}   |   Date Screened: {screen_date}", ln=True)

    pdf.set_y(86)
    pdf.set_text_color(33, 33, 33)

    # Verification Statement
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 8, "Compliance Verification Summary", ln=True)
    pdf.set_font("Arial", "", 10)
    verification_msg = (
        f"This document confirms that the research artifacts submitted by {researcher_name} "
        f"({researcher_org}) were pre-screened through the Blount County Schools (BCS) Research Review "
        "Portal. The submitted materials demonstrated alignment with BCS Board Policy 6.4001, the BCS "
        "Regulations and Procedures for Conducting Research Studies, and applicable federal privacy and "
        "ethical standards."
    )
    pdf.multi_cell(0, 6, sanitize_pdf_text(verification_msg))

    if file_list:
        pdf.ln(3)
        pdf.set_font("Arial", "B", 10)
        pdf.cell(0, 6, "Screened Artifacts:", ln=True)
        pdf.set_font("Arial", "", 9)
        for fname in file_list:
            pdf.cell(0, 5, sanitize_pdf_text(f"  - {fname}"), ln=True)

    pdf.ln(6)

    # Track-Specific Next Steps
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 8, "Required Next Steps for Official Approval", ln=True)
    pdf.set_font("Arial", "", 10)

    if mode == "AP Research Student":
        steps = [
            "1. Confirm File Naming Conventions: Verify that all final PDF files follow the required format (Last name, First name - [Document Type].pdf).",
            "2. Submit to School IRB Committee: Submit this Pre-Screening Approval Certificate along with all screened PDF artifacts to your AP Research Teacher for review by your School IRB Committee. Do NOT send student proposals to the District office.",
            "3. Obtain Site Permission: Once your School IRB Committee issues your official IRB Approval Letter, present it to your building-level head principal (if not part of the IRB committee) to request site permission before beginning any data collection."
        ]
    else:
        steps = [
            "1. Confirm File Naming & Sharing Settings: Ensure all documents follow the required naming convention (Lastname_Institution_Document_Year.pdf) and that any shared links have proper viewing permissions enabled.",
            "2. Submit to District C&I Department: Email this Pre-Screening Approval Certificate along with your screened proposal packet, instruments, and consent forms to Research@blountk12.org.",
            "3. District Review Schedule: External research proposals are reviewed no more than two (2) times per month and must be received no later than the first Monday of each month.",
            "4. Site-Level Approval & Final Report: Upon receiving official District Committee approval, contact the principal(s) of the participating school(s) for final site-level approval prior to data collection. Send a copy of the completed study to Research@blountk12.org upon conclusion."
        ]

    for step in steps:
        pdf.multi_cell(0, 6, sanitize_pdf_text(step))
        pdf.ln(2)

    pdf.ln(6)
    pdf.set_draw_color(180, 180, 180)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(4)

    # Disclaimer Footer
    pdf.set_font("Arial", "I", 9)
    pdf.set_text_color(90, 90, 90)
    disclaimer = (
        "Note: This certificate verifies automated pre-screening compliance only and does not constitute "
        "final approval to begin research. Data collection may not begin until official written approval "
        "is granted by the School IRB Committee (AP Research) or the BCS District Research Committee and "
        "building principal (External Researchers)."
    )
    pdf.multi_cell(0, 5, sanitize_pdf_text(disclaimer))

    raw_out = pdf.output(dest="S")
    if isinstance(raw_out, str):
        return raw_out.encode("latin-1")
    return bytes(raw_out)

# ==========================================
# MODE A: AP RESEARCH STUDENT
# ==========================================
if user_mode == "AP Research Student":
    
    col_logo, col_text = st.columns([1, 8]) 
    with col_logo:
        try:
            st.image("APlogo.png", width=100)
        except Exception:
            st.header("🛡️") 
            
    with col_text:
        st.title("AP Research IRB Self-Check Tool")
    
    with st.expander("🗺️ View Research Workflow Map"):
        st.graphviz_chart("""
        digraph {
            rankdir=TB;
            node [shape=box, style="filled,rounded", fontname="Sans-Serif"];
            node [fillcolor="#e1f5fe" color="#01579b"];
            subgraph cluster_0 { label = "Phase 1: Development"; style=dashed; color=grey; Draft -> Inst; }
            subgraph cluster_1 { label = "Phase 2: AI Compliance Check"; style=filled; color="#e8f5e9"; node [fillcolor="#c8e6c9" color="#2e7d32"]; Upload -> Check; Check -> Pass; Check -> Fail; Fail -> Upload [label="Fix & Re-upload"]; Inst -> Upload; }
            subgraph cluster_2 { label = "Phase 3: School IRB Approval"; style=filled; color="#fff9c4"; node [fillcolor="#fff59d" color="#fbc02d"]; Pass -> Submit; Submit -> Review; Review -> Approve; Review -> Fail [label="Denied"]; }
            subgraph cluster_3 { label = "Phase 4: Implementation"; style=filled; color="#f3e5f5"; node [fillcolor="#e1bee7" color="#7b1fa2"]; Approve -> Principal; Principal -> Start [label="Site Permission"]; }
        }
        """)
    
    st.markdown("**For BCS Students:** Screen your research documents against **Policy 6.4001** and **AP Ethics Standards**.&nbsp; Check the sidebar resource to **confirm file-naming standards** for each of your files.")

    # Researcher Identification (Printed on Approval Certificate)
    st.markdown("### Researcher Identification")
    id_col1, id_col2 = st.columns(2)
    with id_col1:
        researcher_name = st.text_input("Student Researcher Full Name *", placeholder="e.g., Jane Doe", key="ap_res_name")
    with id_col2:
        researcher_org = st.selectbox(
            "Home High School *",
            ["Heritage High School", "William Blount High School", "Other BCS High School"],
            key="ap_res_school"
        )

    document_types = [
        "Research Proposal",
        "Survey / Interview Questions",
        "Participant Consent Forms (Parent or Adult)", 
        "Principal/District Permission Forms"
    ]
    selected_docs = st.multiselect("Select documents to screen:", document_types, default=["Research Proposal"])
    
    student_inputs = {}
    uploaded_filenames = []

    if "Research Proposal" in selected_docs:
        st.markdown("### 1. Research Proposal")
        prop_files = st.file_uploader("Upload Proposal (PDFs)", type="pdf", key="ap_prop", accept_multiple_files=True)
        if prop_files:
            combined_text = ""
            for f in prop_files:
                combined_text += extract_text(f) + "\n\n"
                uploaded_filenames.append(f.name)
            student_inputs["PROPOSAL"] = combined_text

    if "Survey / Interview Questions" in selected_docs:
        st.markdown("### 2. Survey or Interview Script")
        input_method = st.radio("Input Method:", ["Paste Text", "Upload PDF"], horizontal=True, key="ap_survey_toggle")
        
        if input_method == "Paste Text":
            st.info("💡 Tip: For Google Forms, Ctrl+A -> Copy -> Paste here.")
            text = st.text_area("Paste text here:", height=200, key="ap_survey_text")
            if text:
                student_inputs["SURVEY"] = text
                uploaded_filenames.append("Survey / Interview Script (Pasted Text)")
        else:
            file = st.file_uploader("Upload Survey PDF", type="pdf", key="ap_survey_file")
            if file:
                student_inputs["SURVEY"] = extract_text(file)
                uploaded_filenames.append(file.name)

    if "Participant Consent Forms (Parent or Adult)" in selected_docs:
        st.markdown("### 3. Participant Consent Forms")
        st.caption("Upload Parent Permission (for Minors) OR Adult Consent (for 18+).")
        file = st.file_uploader("Upload Consent PDF", type="pdf", key="ap_consent")
        if file:
            student_inputs["CONSENT_FORMS"] = extract_text(file)
            uploaded_filenames.append(file.name)

    if "Principal/District Permission Forms" in selected_docs:
        st.markdown("### 4. Principal/District Permission Forms")
        file = st.file_uploader("Upload Permission Form (PDF)", type="pdf", key="ap_perm")
        if file:
            student_inputs["PERMISSION_FORM"] = extract_text(file)
            uploaded_filenames.append(file.name)

    # --- ENHANCED SYSTEM PROMPT (STUDENT) ---
    system_prompt = f"""
    ROLE: A helpful, encouraging AP Research Mentor and Compliance Guide.
    
    INSTRUCTION: Review the student proposal for compliance with Policy 6.4001, AP Ethics, and the specific District Standards provided below.
    
    **TONE GUIDE:** Be clear, encouraging, and supportive. Use "We" and "You".
    
    **REVIEW STRATEGY & ANTI-HALLUCINATION PROTOCOL:**
    1. **SUBJECT TRIAGE:** Determine if the participants are MINORS or ADULTS. Check for the appropriate consent form.
    2. **DOUBLE-CHECK PROTOCOL:** Do NOT declare information missing without looking closely. 
       - *Data Destruction Check:* Search the text specifically for keywords like "destroy", "delete", "shred", "erase", along with dates/months/years. If they provide a specific date and method, it PASSES. Do NOT fail them falsely.
       - *Prohibited Topics Check:* If they explicitly state they will not cover political, religious, or firearm topics, it PASSES.
    3. **CHECK AGAINST SOURCE:** Compare the student's work specifically against the 'DISTRICT_STANDARDS' text provided below.
    4. **EDUCATIONAL RATIONALE:** Explain the "Why" simply.
    
    **STRICT CONSTRAINTS:** Focus ONLY on regulatory compliance, not grammar. Do NOT rewrite the student's text.
    
    **SOURCE OF TRUTH (DISTRICT STANDARDS):**
    \"\"\"{DISTRICT_STANDARDS_TEXT}\"\"\"
    
    **OUTPUT FORMAT:**
    Line 1 MUST be strictly either `STATUS: PASSED` or `STATUS: REVISION NEEDED`.

    - IF `STATUS: PASSED`:
      Provide a brief, encouraging **Compliance Summary** (2-3 sentences) confirming the specific elements verified (e.g., appropriate participant consent, prohibited topics statement, and data destruction date/method). Do NOT include an Action Plan or Action Steps.

    - IF `STATUS: REVISION NEEDED`:
      Provide an **ACTION PLAN** formatted as:
      * **[Action Item 1]:** [Clear, simple instruction to fix the missing item]
        * *Why is this needed?* "[Simple explanation citing the Policy text above]"
    """

# ==========================================
# MODE B: EXTERNAL / HIGHER ED RESEARCHER
# ==========================================
else:
    st.title("🏛️ External Research Proposal Review")
    st.info("### 📋 Criteria for External Proposals")
    st.markdown("All research requests involving Blount County Schools (BCS) are critiqued against District Standards (Policy 6.4001).&nbsp; Check the sidebar resource to **confirm file-naming standards** for each of your files.")

    # Researcher Identification (Printed on Approval Certificate)
    st.markdown("### Researcher Identification")
    id_col1, id_col2 = st.columns(2)
    with id_col1:
        researcher_name = st.text_input("Principal Investigator / Researcher Full Name *", placeholder="e.g., Dr. Robert Smith", key="ext_res_name")
    with id_col2:
        researcher_org = st.text_input("Affiliated University / Institution *", placeholder="e.g., University of Tennessee", key="ext_res_inst")

    external_inputs = {}
    uploaded_filenames = []
    
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### 1. Main Proposal Packet")
        st.caption("Purpose, Methodology, Benefit, Logistics.")
        prop_files = st.file_uploader("Upload Full Proposal (PDFs)", type="pdf", key="ext_prop", accept_multiple_files=True)
        if prop_files:
            combined_text = ""
            for f in prop_files:
                combined_text += extract_text(f) + "\n\n"
                uploaded_filenames.append(f.name)
            external_inputs["FULL_PROPOSAL"] = combined_text

    with col2:
        st.markdown("### 2. Instruments & Consents")
        st.caption("Surveys, Protocols, Consent Forms.")
        inst_files = st.file_uploader("Upload Instruments (PDFs)", type="pdf", key="ext_inst", accept_multiple_files=True)
        if inst_files:
            combined_text = ""
            for f in inst_files:
                combined_text += extract_text(f) + "\n\n"
                uploaded_filenames.append(f.name)
            external_inputs["INSTRUMENTS"] = combined_text

    # --- ENHANCED SYSTEM PROMPT (EXTERNAL) ---
    system_prompt = f"""
    ROLE: Research Committee Reviewer for Blount County Schools (BCS).
    TASK: Analyze the external research proposal against Board Policy 6.4001 and the updated Regulations provided below.

    **REVIEW STRATEGY & ANTI-HALLUCINATION PROTOCOL:**
    1. **SUBJECT TRIAGE:** Determine if the participants are MINORS or ADULTS. Check for appropriate consent.
    2. **DOUBLE-CHECK PROTOCOL:** Do NOT declare information missing without looking closely. 
       - *Data Destruction Check:* Search the text specifically for keywords like "destroy", "delete", "shred", "erase", along with dates/months/years. If they provide a timeline/date and method, it PASSES.
       - *Prohibited Topics Check:* If they explicitly state they will not cover political, religious, or firearm topics, it PASSES.
    3. **CHECK AGAINST SOURCE:** Compare the proposal specifically
