from .models import Evidence, Conflict, RFI, Trace

PROJECT = {"id": "bayview", "name": "Bayview Medical Center Expansion", "location": "Oakland, CA", "status": "Active", "fictional": True}

DOCUMENTS = [
    {"id": "spec-033000", "file_name": "033000-Cast-in-Place-Concrete.pdf", "type": "Technical specification", "revision": "Rev 2", "date": "2026-03-14", "pages": 18, "status": "Indexed"},
    {"id": "structural-set", "file_name": "Structural Drawings - Foundation Set.pdf", "type": "Structural drawings", "revision": "Rev 1", "date": "2026-03-10", "pages": 42, "status": "Indexed"},
    {"id": "addendum-02", "file_name": "Addendum 02 - Structural Clarifications.pdf", "type": "Addendum", "revision": "Rev 0", "date": "2026-03-18", "pages": 6, "status": "Indexed"},
    {"id": "prime-contract", "file_name": "Prime Contract - General Conditions.docx", "type": "Prime contract", "revision": "Executed", "date": "2026-02-28", "pages": None, "status": "Indexed"},
]

EVIDENCE = [
    Evidence(document_id="spec-033000", file_name="033000-Cast-in-Place-Concrete.pdf", revision="Rev 2", page_or_section="p. 7", section="03 30 00 §2.3.A", excerpt="Structural concrete for the parking structure columns shall have a minimum compressive strength of 4,000 psi at 28 days."),
    Evidence(document_id="structural-set", file_name="Structural Drawings - Foundation Set.pdf", revision="Rev 1", page_or_section="S-204", section="Foundation Schedule", excerpt="C5 / Parking Structure Column: f'c = 5,000 psi. Coordinate reinforcing with Detail 7/S-512."),
    Evidence(document_id="addendum-02", file_name="Addendum 02 - Structural Clarifications.pdf", revision="Rev 0", page_or_section="p. 3", section="Question 12", excerpt="Addendum 02 does not revise the concrete strength shown in the Structural Drawings for parking structure columns."),
]

CONFLICTS = [Conflict(id="C-001", category="Quantity / technical requirement", status="open", title="Parking structure column concrete strength differs", affected_scope="Parking structure — structural columns", explanation="The concrete specification states 4,000 psi while the structural drawing schedule states 5,000 psi for the same parking structure column scope. Addendum 02 confirms it does not revise the drawing value. The system does not select the governing engineering requirement.", uncertainty="Medium: document hierarchy and engineer-of-record direction are not established in the available evidence.", suggested_clarification="Please confirm the governing 28-day compressive strength for parking structure columns and identify the controlling contract document.", evidence=EVIDENCE)]

RFIS = [RFI(id="RFI-001", number="RFI-001", subject="Parking structure column concrete strength", status="draft", description="The project documents contain different concrete strength requirements for parking structure columns.", clarification_requested="Please confirm the governing 28-day compressive strength for parking structure columns and identify the controlling contract document.", specification_section="03 30 00", evidence=EVIDENCE[:2])]

TRACES = [Trace(workflow_id="wf-demo-001", component="Conflict detector", input_summary="3 indexed source passages for parking structure columns", output_summary="1 unresolved conflicting requirement; governing value not inferred", duration_ms=18, validation="passed"), Trace(workflow_id="wf-demo-001", component="RFI drafter", input_summary="Conflict C-001", output_summary="RFI-001 draft with 2 source citations", duration_ms=9, validation="passed")]

