import frappe
from finex_loan_application.api import request_lead
from finex_loan_application.setup import DATA, FILES
no_cache=1

def get_context(context):
    context.no_cache=1
    context.token=frappe.form_dict.get('token','')
    context.valid=False
    try:
        request_lead(context.token)
        context.valid=True
    except frappe.ValidationError:
        frappe.clear_messages()
    context.fields=DATA
    context.files=FILES
