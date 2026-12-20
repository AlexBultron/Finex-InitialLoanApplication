import frappe
from finex_loan_application.api import request_lead
from finex_loan_application.setup import DATA, FILES
from finex_loan_application.requirements import GROUPS, CLIENT_IDS
no_cache = 1

def get_context(context):
    context.no_cache = 1
    context.token = (frappe.request.args.get('token') or '').strip()
    context.valid = False
    context.redesign = {}
    context.ci_url = None
    context.saved = {k: "" for k in DATA}
    context.saved_files = []
    context.saved_step = 0
    context.industry_groups = GROUPS
    context.client_ids = CLIENT_IDS
    context.fields = DATA
    context.files = FILES
    try:
        doc = request_lead(context.token)
        context.saved = {k: str(doc.get('finex_'+k) or '') for k in DATA}
        context.saved_files = [k for k in FILES if doc.get('finex_'+k)]
        context.saved_step = max(0,min(5,frappe.utils.cint(doc.get("finex_draft_step"))))
        from finex_loan_application.redesign import state, ci_ready
        context.redesign = state(doc)
        if ci_ready(doc): context.ci_url = "/app/lead/" + doc.name
        context.valid = True
    except frappe.ValidationError:
        frappe.clear_messages()
    return context
