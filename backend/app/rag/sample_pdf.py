"""Generates a valid multi-page sample PDF for CampusRule AI out-of-the-box testing."""

from __future__ import annotations

from pathlib import Path

SAMPLE_PAGES: list[tuple[str, list[str]]] = [
    (
        "CampusRule University - Academic Integrity & Attendance Policy (Page 1)",
        [
            "Section 1.1: Academic Integrity and Plagiarism",
            "All submitted coursework, laboratory reports, and examinations must represent",
            "the student's original work. Plagiarism, unauthorized collaboration, or",
            "uncited use of generative AI tools in graded assessments is prohibited",
            "unless explicitly authorized in the course syllabus.",
            "First-time minor infractions may result in a failing grade on the",
            "assignment and mandatory completion of an academic ethics workshop.",
            "Repeated or severe violations are referred to the Academic Conduct Board",
            "and may result in course failure, suspension, or expulsion.",
            "",
            "Section 1.2: Attendance and Excused Absences",
            "Regular attendance is expected for all lectures, seminars, and labs.",
            "Students may miss up to three (3) unexcused sessions per semester in",
            "standard 3-credit courses without grade penalty. Medical emergencies,",
            "bereavement, and university-sponsored events qualify as excused absences",
            "when documentation is submitted to the Dean of Students within 5 business days.",
        ],
    ),
    (
        "CampusRule University - Grading, Drops & Exam Accommodations (Page 2)",
        [
            "Section 2.1: Course Withdrawal and Drop Deadlines",
            "Students may add or drop courses without transcript notation during the",
            "first ten (10) instructional days of the semester (Add/Drop Period).",
            "Withdrawals after Day 10 and through Week 9 receive a 'W' grade on the",
            "official transcript and do not affect cumulative GPA. Withdrawals after",
            "Week 9 are permitted only for documented medical or compassionate reasons.",
            "",
            "Section 2.2: Minimum GPA and Academic Standing",
            "Undergraduate students must maintain a minimum cumulative GPA of 2.00",
            "to remain in Good Academic Standing. A student whose cumulative GPA falls",
            "below 2.00 is placed on Academic Probation for the following semester and",
            "must meet with an academic advisor before registering for classes.",
            "",
            "Section 2.3: Examination Accommodations",
            "Students registered with the Office of Accessibility Services are entitled",
            "to extended time, reduced-distraction testing rooms, or assistive technology.",
            "Accommodation requests must be submitted at least 7 calendar days prior",
            "to any scheduled midterm or final examination.",
        ],
    ),
    (
        "CampusRule University - Research Ethics & Appeals Procedure (Page 3)",
        [
            "Section 3.1: Grade Appeal Procedure",
            "A student who believes a final course grade was assigned in error or",
            "contrary to published syllabus criteria must first contact the instructor",
            "in writing within 15 business days of grade posting. If unresolved, the",
            "student may file a formal appeal with the Department Chair within 10",
            "additional business days, attaching graded work and the course syllabus.",
            "",
            "Section 3.2: Human Subjects and Data Research",
            "Any undergraduate or graduate research involving human participants,",
            "surveys, or identifiable student records requires prior Institutional",
            "Review Board (IRB) approval before data collection begins.",
            "",
            "Section 3.3: Tuition Refund Schedule",
            "100% tuition refund is granted for drops during Week 1; 75% during Week 2;",
            "50% during Week 3; and 0% refund starting Week 4 of the academic term.",
        ],
    ),
]


def _escape_pdf_text(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_sample_pdf_bytes() -> bytes:
    """Build a minimal, standards-compliant PDF 1.4 document with 3 text pages."""
    objects: list[bytes] = []

    # 1: Catalog, 2: Pages, 3: Font (Helvetica)
    page_count = len(SAMPLE_PAGES)
    first_page_obj = 4
    kids_refs = " ".join(f"{first_page_obj + i * 2} 0 R" for i in range(page_count))

    objects.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    objects.append(
        f"2 0 obj\n<< /Type /Pages /Kids [{kids_refs}] /Count {page_count} >>\nendobj\n".encode("ascii")
    )
    objects.append(
        b"3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n"
    )

    for idx, (title, lines) in enumerate(SAMPLE_PAGES):
        page_obj_num = first_page_obj + idx * 2
        content_obj_num = page_obj_num + 1

        stream_lines = [
            "BT",
            "/F1 13 Tf",
            "54 744 Td",
            f"({_escape_pdf_text(title)}) Tj",
            "/F1 10.5 Tf",
            "0 -26 Td",
        ]
        for line in lines:
            if line:
                stream_lines.append(f"({_escape_pdf_text(line)}) Tj")
            stream_lines.append("0 -16 Td")
        stream_lines.append("ET")
        stream_data = "\n".join(stream_lines).encode("latin-1")

        objects.append(
            (
                f"{page_obj_num} 0 obj\n"
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_obj_num} 0 R >>\n"
                f"endobj\n"
            ).encode("ascii")
        )
        objects.append(
            (
                f"{content_obj_num} 0 obj\n"
                f"<< /Length {len(stream_data)} >>\n"
                f"stream\n"
            ).encode("ascii")
            + stream_data
            + b"\nendstream\nendobj\n"
        )

    header = b"%PDF-1.4\n"
    body = bytearray()
    offsets: list[int] = [0]
    cursor = len(header)
    for obj in objects:
        offsets.append(cursor)
        body.extend(obj)
        cursor += len(obj)

    xref_offset = cursor
    xref_lines = [f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"]
    for off in offsets[1:]:
        xref_lines.append(f"{off:010d} 00000 n \n")
    trailer = (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF\n"
    )
    return header + bytes(body) + "".join(xref_lines).encode("ascii") + trailer.encode("ascii")


def ensure_sample_pdf(target_dir: Path) -> Path:
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / "CampusRule_Academic_Handbook_2026.pdf"
    if not path.exists():
        path.write_bytes(build_sample_pdf_bytes())
    return path
