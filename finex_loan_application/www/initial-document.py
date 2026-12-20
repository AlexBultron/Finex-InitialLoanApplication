
import frappe
from finex_loan_application.api import request_lead
from finex_loan_application.setup import DATA, FILES

no_cache = 1


def get_context(context):
    print("FINEX CONTROLLER EXECUTED", flush=True)
    context.no_cache = 1
    context.valid = False

    # Retrieve token directly from the HTTP request
    context.token = (
        frappe.request.args.get("token")
        or frappe.form_dict.get("token")
        or ""
    ).strip()

    # Validate the application link
    try:
        if not context.token:
            frappe.throw("Application token is missing.")

        request_lead(context.token)
        context.valid = True

    except frappe.ValidationError as e:
        context.valid = False

        frappe.logger("finex_application", allow_site=True).warning(
            f"Application validation failed. "
            f"Token length: {len(context.token)}. "
            f"User: {frappe.session.user}. "
            f"Error type: {type(e).__name__}"
        )

        frappe.clear_messages()

    context.fields = DATA
    context.files = FILES

    return context
