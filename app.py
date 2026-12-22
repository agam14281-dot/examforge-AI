import streamlit as st
from google import genai
from pypdf import PdfReader
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
import io

st.set_page_config(page_title="ExamForge AI - Test Paper Generator", layout="centered")
st.title("ExamForge AI: Print-Ready Test Generator")
st.caption("Turn any chapter PDF into a formatted CBSE / JEE / NEET exam paper in 30 seconds.")

# Sidebar for setup & institute branding
with st.sidebar:
    st.header("1. API & Institute Setup")
    api_key = st.text_input("Enter Gemini API Key", type="password")
    institute_name = st.text_input("Coaching Institute Name", value="APEX SCIENCE ACADEMY")
    exam_type = st.selectbox("Exam Pattern", ["CBSE Class 10 Board", "JEE Main Pattern", "NEET UG Pattern"])
    difficulty = st.select_slider("Difficulty Level", options=["Easy", "Moderate", "Hard / Tricky"], value="Moderate")
    total_marks = st.number_input("Total Marks", min_value=10, max_value=200, value=40, step=5)

uploaded_pdf = st.file_uploader("2. Upload Chapter PDF or Notes", type=["pdf"])

def extract_text_from_pdf(pdf_file):
    reader = PdfReader(pdf_file)
    text = ""
    for page in reader.pages[:15]:  # Limit to first 15 pages for speed
        extracted = page.extract_text()
        if extracted:
            text += extracted + "\n"
    return text

def create_pdf(content_text, inst_name, exam_title, is_answer_key=False):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()
    
    header_style = ParagraphStyle(
        'HeaderStyle',
        parent=styles['Heading1'],
        alignment=TA_CENTER,
        fontSize=15,
        spaceAfter=4
    )
    sub_style = ParagraphStyle(
        'SubStyle',
        parent=styles['Normal'],
        alignment=TA_CENTER,
        fontSize=10,
        spaceAfter=14
    )
    body_style = ParagraphStyle(
        'BodyStyle',
        parent=styles['Normal'],
        fontSize=10.5,
        leading=15,
        spaceAfter=6
    )

    story = []
    story.append(Paragraph(inst_name.upper(), header_style))
    doc_label = f"{exam_title} — OFFICIAL ANSWER KEY & MARKING SCHEME" if is_answer_key else f"{exam_title} | Max Marks: {total_marks}"
    story.append(Paragraph(doc_label, sub_style))
    story.append(Spacer(1, 8))

    for line in content_text.split("\n"):
        clean_line = line.strip()
        if clean_line:
            safe_line = clean_line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            story.append(Paragraph(safe_line, body_style))

    doc.build(story)
    buffer.seek(0)
    return buffer

if st.button("Generate Print-Ready Test Paper", type="primary"):
    if not api_key:
        st.error("Please enter your free Gemini API key in the left sidebar.")
    elif not uploaded_pdf:
        st.error("Please upload a chapter PDF first.")
    else:
        with st.spinner("Reading chapter and drafting exam questions..."):
            chapter_text = extract_text_from_pdf(uploaded_pdf)
            client = genai.Client(api_key=api_key)
            
            prompt = f"""
            You are an expert Indian exam paper setter for {exam_type}.
            Based strictly on the chapter text provided below, create a high-quality, non-generic test paper worth {total_marks} marks at a {difficulty} difficulty level.

            Rules:
            - Follow the authentic {exam_type} structure (include Section A: MCQs & Assertion-Reasoning, Section B: Short Answer / Numericals, Section C: Case-Based / Long Answer).
            - Include mark weightage in brackets at the end of every question, e.g., [1 Mark] or [4 Marks].
            - Do NOT use markdown asterisks (** or ##) anywhere in the output. Use clean plain text numbering.
            - Separate the Question Paper and the Answer Key using the exact delimiter: ===ANSWER_KEY===

            Chapter Text:
            {chapter_text[:18000]}
            """

            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt
            )
            
            full_output = response.text
            if "===ANSWER_KEY===" in full_output:
                paper_part, key_part = full_output.split("===ANSWER_KEY===", 1)
            else:
                paper_part, key_part = full_output, "Answer key not separated."

            st.success("Test paper and marking scheme generated!")

            col1, col2 = st.columns(2)
            with col1:
                paper_pdf = create_pdf(paper_part, institute_name, exam_type, is_answer_key=False)
                st.download_button(
                    label="Download Question Paper (PDF)",
                    data=paper_pdf,
                    file_name=f"{institute_name.replace(' ', '_')}_Test_Paper.pdf",
                    mime="application/pdf"
                )
            with col2:
                key_pdf = create_pdf(key_part, institute_name, exam_type, is_answer_key=True)
                st.download_button(
                    label="Download Answer Key (PDF)",
                    data=key_pdf,
                    file_name=f"{institute_name.replace(' ', '_')}_Answer_Key.pdf",
                    mime="application/pdf"
                )

            with st.expander("Preview Generated Paper"):
                st.text(paper_part)
