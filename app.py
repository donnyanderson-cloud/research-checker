import streamlit as st
from google import genai
from google.genai import types
from PyPDF2 import PdfReader
import importlib.metadata
import random
import requests

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="BCS Research Review Portal", 
    page_icon="🏫", 
    layout="wide",
    initial_sidebar_state="expanded"
)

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
    with st.expander("🆕 App Updates (v4.0)"):
        st.markdown("""
        **Latest Improvements:**
        * ⚡ **Upgraded AI Engine:** Migrated to the new `google-genai` SDK and active Gemini 3.5 / 4 models for faster, more reliable screening.
        * 🔍 **Enhanced AI Scanning:** Improved text extraction to prevent the AI from missing dates or data destruction methods.
        * 📋 **Live Procedures Sync:** Automatically pulls the latest BCS Research Regulations document.
        * 🏆 **Exemplar Library:** Model proposals to help you start.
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

    document_types = [
        "Research Proposal",
        "Survey / Interview Questions",
        "Participant Consent Forms (Parent or Adult)", 
        "Principal/District Permission Forms"
    ]
    selected_docs = st.multiselect("Select documents to screen:", document_types, default=["Research Proposal"])
    
    student_inputs = {}

    if "Research Proposal" in selected_docs:
        st.markdown("### 1. Research Proposal")
        prop_files = st.file_uploader("Upload Proposal (PDFs)", type="pdf", key="ap_prop", accept_multiple_files=True)
        if prop_files:
            combined_text = ""
            for f in prop_files:
                combined_text += extract_text(f) + "\n\n"
            student_inputs["PROPOSAL"] = combined_text

    if "Survey / Interview Questions" in selected_docs:
        st.markdown("### 2. Survey or Interview Script")
        input_method = st.radio("Input Method:", ["Paste Text", "Upload PDF"], horizontal=True, key="ap_survey_toggle")
        
        if input_method == "Paste Text":
            st.info("💡 Tip: For Google Forms, Ctrl+A -> Copy -> Paste here.")
            text = st.text_area("Paste text here:", height=200, key="ap_survey_text")
            if text: student_inputs["SURVEY"] = text
        else:
            file = st.file_uploader("Upload Survey PDF", type="pdf", key="ap_survey_file")
            if file: student_inputs["SURVEY"] = extract_text(file)

    if "Participant Consent Forms (Parent or Adult)" in selected_docs:
        st.markdown("### 3. Participant Consent Forms")
        st.caption("Upload Parent Permission (for Minors) OR Adult Consent (for 18+).")
        file = st.file_uploader("Upload Consent PDF", type="pdf", key="ap_consent")
        if file: student_inputs["CONSENT_FORMS"] = extract_text(file)

    if "Principal/District Permission Forms" in selected_docs:
        st.markdown("### 4. Principal/District Permission Forms")
        file = st.file_uploader("Upload Permission Form (PDF)", type="pdf", key="ap_perm")
        if file: student_inputs["PERMISSION_FORM"] = extract_text(file)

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
    - STATUS: [✅ PASS] or [❌ REVISION NEEDED]
    - ACTION PLAN:
      * **[Action Item 1]:** [Clear, simple instruction]
        * *Why is this needed?* "[Simple explanation citing the Policy text above]"
    """

# ==========================================
# MODE B: EXTERNAL / HIGHER ED RESEARCHER
# ==========================================
else:
    st.title("🏛️ External Research Proposal Review")
    st.info("### 📋 Criteria for External Proposals")
    st.markdown("All research requests involving Blount County Schools (BCS) are critiqued against District Standards (Policy 6.4001).&nbsp; Check the sidebar resource to **confirm file-naming standards** for each of your files.")

    external_inputs = {}
    
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### 1. Main Proposal Packet")
        st.caption("Purpose, Methodology, Benefit, Logistics.")
        prop_files = st.file_uploader("Upload Full Proposal (PDFs)", type="pdf", key="ext_prop", accept_multiple_files=True)
        if prop_files:
            combined_text = ""
            for f in prop_files:
                combined_text += extract_text(f) + "\n\n"
            external_inputs["FULL_PROPOSAL"] = combined_text

    with col2:
        st.markdown("### 2. Instruments & Consents")
        st.caption("Surveys, Protocols, Consent Forms.")
        inst_files = st.file_uploader("Upload Instruments (PDFs)", type="pdf", key="ext_inst", accept_multiple_files=True)
        if inst_files:
            combined_text = ""
            for f in inst_files:
                combined_text += extract_text(f) + "\n\n"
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
    3. **CHECK AGAINST SOURCE:** Compare the proposal specifically against the 'DISTRICT_STANDARDS' text provided below.
    4. **EDUCATIONAL RATIONALE:** Explain **WHY** the revision is needed by citing the standards below.

    **STRICT CONSTRAINTS:** Focus ONLY on regulatory compliance. Do not provide specific rewrite examples.

    **SOURCE OF TRUTH (DISTRICT STANDARDS):**
    \"\"\"{DISTRICT_STANDARDS_TEXT}\"\"\"

    OUTPUT FORMAT:
    - STATUS: [✅ RECOMMEND FOR REVIEW] or [❌ REVISION NEEDED]
    - ACTION PLAN & RATIONALE:
      * **[Action Step 1]:** [Clear instruction to fix missing items]
        * *Rationale:* "[Brief explanation citing the Standard text]"
    """
    
    student_inputs = external_inputs

# ==========================================
# EXECUTION LOGIC (NEW google-genai SDK)
# ==========================================
if st.button("Run Compliance Check"):
    if not api_key:
        st.error("⚠️ Please enter a Google API Key in the sidebar.")
    elif not student_inputs:
        st.warning("Please upload at least one document.")
    else:
        status = st.empty() 
        status.info("🔌 Connecting to AI Services...")
        
        client = genai.Client(api_key=api_key)
        
        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0.1,
            top_p=0.95,
            top_k=40,
            max_output_tokens=8192,
            safety_settings=[
                types.SafetySetting(category="HARM_CATEGORY_HARASSMENT", threshold="BLOCK_ONLY_HIGH"),
                types.SafetySetting(category="HARM_CATEGORY_HATE_SPEECH", threshold="BLOCK_ONLY_HIGH"),
                types.SafetySetting(category="HARM_CATEGORY_SEXUALLY_EXPLICIT", threshold="BLOCK_ONLY_HIGH"),
                types.SafetySetting(category="HARM_CATEGORY_DANGEROUS_CONTENT", threshold="BLOCK_ONLY_HIGH"),
            ]
        )

        status.info("📄 Reading your PDF files...")
        user_message = "Analyze the following documents for compliance:\n"
        
        total_chars = 0
        for doc_type, content in student_inputs.items():
            clean_content = str(content)[:40000]
            total_chars += len(clean_content)
            user_message += f"\n--- {doc_type} ---\n{clean_content}\n" 
        
        status.info(f"📤 Sending {total_chars} characters to Gemini AI...")

        # Active, high-throughput models (ordered by speed/efficiency)
        target_models = [
            "gemini-3.5-flash-lite",
            "gemini-4-hydrogen",
            "gemini-3.1-flash-lite",
            "gemini-2.5-flash-lite"
        ]

        response = None
        success = False
        connected_model = ""

        with st.spinner("🤖 Analyzing documents..."):
            for model_name in target_models:
                try:
                    response = client.models.generate_content(
                        model=model_name,
                        contents=user_message,
                        config=config
                    )
                    success = True
                    connected_model = model_name
                    break 
                except Exception:
                    continue

        if success and response:
            st.toast(f"✅ Connected to: {connected_model}", icon="⚡")
            status.success("✅ Analysis Complete!")
            st.markdown("---")
            st.markdown(response.text)
            
            st.markdown("---")
            st.subheader("📬 Next Steps")
            
            if user_mode == "AP Research Student":
                st.success("""
                **✅ If all of your artifacts have passed:**
                1. Submit your screened files to your **AP Research Teacher / School IRB** for final approval.
                2. Ensure all file naming conventions are correct before submission.
                """)
                st.error("""
                **❌ If your Status is REVISION NEEDED:**
                * Review the "Action Plan" above.
                * Edit your documents to address the missing policy requirements.
                * **Re-run this check** until you get a PASS status.
                """)
            else: 
                st.success("""
                **✅ If all of your artifacts have passed:**
                Please email your screened files to Blount County Schools (**research@blountk12.org**) for final approval. 
                *⚠️ Make sure that all file sharing options have been addressed prior to your email submission.*
                """)
                st.error("""
                **❌ If the Analysis says "REVISION NEEDED":**
                Please correct the items listed in the checklist above before emailing the district. 
                **Non-compliant proposals will be automatically returned.**
                """)
        else:
            status.error("❌ Connection Failed")
            st.error("""
            **All models failed.** Please check your Quota usage at https://ai.google.dev/usage. 
            You may need to create a new API Key if your daily limit is reached.
            """)
