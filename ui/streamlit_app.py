"""
Streamlit frontend for resume parser.
"""

import os
import sys

import httpx
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

st.set_page_config(
    page_title="Resume Parser",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.1rem;
        color: #666;
        margin-bottom: 2rem;
    }
    .section-title {
        font-size: 1.3rem;
        font-weight: 600;
        color: #1f2937;
        margin-bottom: 0.8rem;
        border-bottom: 2px solid #3b82f6;
        padding-bottom: 0.3rem;
    }
    .skill-tag {
        display: inline-block;
        background-color: #e0e7ff;
        color: #3730a3;
        padding: 0.25rem 0.75rem;
        border-radius: 9999px;
        font-size: 0.875rem;
        margin: 0.25rem;
    }
</style>
""", unsafe_allow_html=True)


def upload_resume(file) -> dict:
    """Send file to API for parsing."""
    with httpx.Client(timeout=300.0) as client:
        files = {"file": (file.name, file.getvalue(), file.type)}
        response = client.post(f"{API_BASE_URL}/api/upload", files=files)
        
        if response.status_code != 200:
            error = response.json().get("detail", "Unknown error")
            raise Exception(f"Upload failed: {error}")
        
        return response.json()


def get_resume(document_id: str) -> dict:
    """Fetch parsed resume by ID."""
    with httpx.Client(timeout=30.0) as client:
        response = client.get(f"{API_BASE_URL}/api/resume/{document_id}")
        
        if response.status_code == 404:
            raise Exception("Resume not found")
        elif response.status_code != 200:
            raise Exception(f"Failed to retrieve: {response.text}")
        
        return response.json()


def list_resumes() -> list:
    """Get all stored resume IDs."""
    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.get(f"{API_BASE_URL}/api/resumes")
            if response.status_code == 200:
                return response.json().get("resumes", [])
    except Exception:
        pass
    return []


def render_contact_info(contact: dict):
    """Display contact section."""
    st.markdown('<div class="section-title">Contact Information</div>', unsafe_allow_html=True)
    
    cols = st.columns(2)
    
    with cols[0]:
        if contact.get("name"):
            st.markdown(f"**Name:** {contact['name']}")
        if contact.get("email"):
            st.markdown(f"**Email:** {contact['email']}")
        if contact.get("phone"):
            st.markdown(f"**Phone:** {contact['phone']}")
        if contact.get("location"):
            st.markdown(f"**Location:** {contact['location']}")
    
    with cols[1]:
        if contact.get("linkedin"):
            st.markdown(f"**LinkedIn:** [{contact['linkedin']}]({contact['linkedin']})")
        if contact.get("github"):
            st.markdown(f"**GitHub:** [{contact['github']}]({contact['github']})")
        if contact.get("website"):
            st.markdown(f"**Website:** [{contact['website']}]({contact['website']})")


def render_professional_summary(summary: str):
    """Display summary section."""
    if summary:
        st.markdown('<div class="section-title">Professional Summary</div>', unsafe_allow_html=True)
        st.markdown(summary)


def render_work_experience(experiences: list):
    """Display work history."""
    if experiences:
        st.markdown('<div class="section-title">Work Experience</div>', unsafe_allow_html=True)
        
        for exp in experiences:
            with st.container():
                role = exp.get("role", "Position")
                company = exp.get("company", "Company")
                duration = exp.get("duration", "")
                
                st.markdown(f"**{role}** at **{company}**")
                if duration:
                    st.markdown(f"*{duration}*")
                
                for resp in exp.get("responsibilities", []):
                    st.markdown(f"- {resp}")
                
                st.markdown("---")


def render_education(education: list):
    """Display education section."""
    if education:
        st.markdown('<div class="section-title">Education</div>', unsafe_allow_html=True)
        
        for edu in education:
            st.markdown(f"**{edu.get('degree', 'Degree')}**")
            st.markdown(f"*{edu.get('institution', 'Institution')}*")
            if edu.get("year"):
                st.markdown(f"Year: {edu['year']}")
            if edu.get("gpa"):
                st.markdown(f"GPA: {edu['gpa']}")
            st.markdown("---")


def render_skills(skills: list):
    """Display skills as tags."""
    if skills:
        st.markdown('<div class="section-title">Skills</div>', unsafe_allow_html=True)
        skill_html = " ".join([f'<span class="skill-tag">{s}</span>' for s in skills])
        st.markdown(skill_html, unsafe_allow_html=True)


def render_certifications(certifications: list):
    """Display certifications."""
    if certifications:
        st.markdown('<div class="section-title">Certifications</div>', unsafe_allow_html=True)
        
        for cert in certifications:
            text = f"**{cert.get('name', 'Certification')}**"
            if cert.get("issuer"):
                text += f" - {cert['issuer']}"
            if cert.get("date"):
                text += f" ({cert['date']})"
            st.markdown(text)


def render_languages(languages: list):
    """Display languages."""
    if languages:
        st.markdown('<div class="section-title">Languages</div>', unsafe_allow_html=True)
        st.markdown(", ".join(languages))


def render_projects(projects: list):
    """Display projects list."""
    if projects:
        st.markdown('<div class="section-title">Projects</div>', unsafe_allow_html=True)
        for project in projects:
            st.markdown(f"- {project}")


def render_resume_data(data: dict):
    """Render all resume sections."""
    resume_data = data.get("data", {})
    
    render_contact_info(resume_data.get("contact_info", {}))
    st.markdown("")
    
    render_professional_summary(resume_data.get("professional_summary"))
    st.markdown("")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        render_work_experience(resume_data.get("work_experience", []))
        render_projects(resume_data.get("projects", []))
    
    with col2:
        render_education(resume_data.get("education", []))
        render_skills(resume_data.get("skills", []))
        st.markdown("")
        render_certifications(resume_data.get("certifications", []))
        st.markdown("")
        render_languages(resume_data.get("languages", []))


def main():
    """Main app entry point."""
    st.markdown('<div class="main-header">Resume Parser</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-header">Upload a resume (PDF or DOCX) to extract structured information</div>',
        unsafe_allow_html=True
    )
    
    # Sidebar
    with st.sidebar:
        st.header("Options")
        
        st.subheader("Previously Parsed")
        stored_resumes = list_resumes()
        
        if stored_resumes:
            selected = st.selectbox(
                "Load previous:",
                options=[""] + [r["document_id"] for r in stored_resumes],
                format_func=lambda x: "Select..." if x == "" else next(
                    (r["filename"] for r in stored_resumes if r["document_id"] == x), x
                ),
            )
            
            if selected:
                if st.button("Load"):
                    try:
                        with st.spinner("Loading..."):
                            result = get_resume(selected)
                            st.session_state["parsed_result"] = result
                            st.success("Loaded!")
                            st.rerun()
                    except Exception as e:
                        st.error(str(e))
        else:
            st.info("No parsed resumes yet.")
        
        st.markdown("---")
        st.markdown("**API Status**")
        try:
            with httpx.Client(timeout=5.0) as client:
                response = client.get(f"{API_BASE_URL}/")
                if response.status_code == 200:
                    st.success("API is running")
                else:
                    st.warning("Unexpected status")
        except Exception:
            st.error("API not reachable")
    
    # Main area
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.subheader("Upload Resume")
        
        uploaded_file = st.file_uploader(
            "Choose file",
            type=["pdf", "docx", "doc"],
            help="PDF or DOCX format",
        )
        
        if uploaded_file is not None:
            st.info(f"File: **{uploaded_file.name}** ({uploaded_file.size / 1024:.1f} KB)")
            
            if st.button("Extract Information", type="primary", use_container_width=True):
                with st.spinner("Processing..."):
                    try:
                        result = upload_resume(uploaded_file)
                        st.session_state["parsed_result"] = result
                        st.success(f"Done! ID: `{result['document_id']}`")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error: {e}")
    
    with col2:
        if "parsed_result" in st.session_state:
            result = st.session_state["parsed_result"]
            
            st.subheader("Extracted Data")
            st.caption(f"ID: {result['document_id']} | File: {result['filename']}")
            
            tab1, tab2 = st.tabs(["Formatted", "JSON"])
            
            with tab1:
                render_resume_data(result)
            
            with tab2:
                st.json(result["data"])
            
            if st.button("Clear"):
                del st.session_state["parsed_result"]
                st.rerun()
        else:
            st.info("Upload a resume to see results here.")


if __name__ == "__main__":
    main()
