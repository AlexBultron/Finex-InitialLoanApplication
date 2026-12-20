import frappe
<<<<<<< Updated upstream

from finex_loan_application.api import request_lead
from finex_loan_application.setup import DATA, FILES
from frappe.utils import cint

no_cache = 1


def get_context(context):

    context.no_cache = 1

    context.token = (
        frappe.request.args.get("token")
        or frappe.form_dict.get("token")
        or ""
    ).strip()

    # Initialize all template variables
    context.valid = False
    context.fields = DATA
    context.files = FILES

    context.saved = {
        key: "" for key in DATA
    }

    context.saved_files = []
    context.saved_step = 0
    context.last_saved = ""
    context.submission_status = ""

    try:

        # Validate application link
        doc = request_lead(context.token)

        # Restore previously saved information
        context.saved = {
            key: str(doc.get("finex_" + key) or "")
            for key in DATA
        }

        # Restore previously uploaded documents
        context.saved_files = [
            key for key in FILES
            if doc.get("finex_" + key)
        ]

        # Restore last saved step
        context.saved_step = max(
            0,
            min(5, cint(doc.get("finex_draft_step")))
        )

        # Restore last saved timestamp
        context.last_saved = str(
            doc.get("finex_last_saved") or ""
        )

        context.submission_status = (
            doc.get("finex_submission") or "Pending"
        )

        context.valid = True

    except frappe.ValidationError:

        context.valid = False
        frappe.clear_messages()

=======
from finex_loan_application.api import request_lead
from finex_loan_application.setup import DATA, FILES
no_cache = 1

def get_context(context):
    context.no_cache = 1
    context.token = (frappe.request.args.get('token') or '').strip()
    context.valid = False
    context.saved = {k: "" for k in DATA}
    context.saved_files = []
    context.saved_step = 0
    context.fields = DATA
    context.files = FILES
    try:
        doc = request_lead(context.token)
        context.saved = {k: str(doc.get('finex_'+k) or '') for k in DATA}
        context.saved_files = [k for k in FILES if doc.get('finex_'+k)]
        context.saved_step = max(0,min(5,frappe.utils.cint(doc.get("finex_draft_step"))))
        context.valid = True
    except frappe.ValidationError:
        frappe.clear_messages()
>>>>>>> Stashed changes
    return context
