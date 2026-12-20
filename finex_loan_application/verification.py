import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from finex_loan_application.setup import REVIEWS


def install():
    create_custom_fields({'Lead': [{'fieldname': 'finex_verification_panel', 'label': 'Document Verification', 'fieldtype': 'HTML', 'insert_after': 'finex_review_tab'}]}, update=True)
    for key in REVIEWS:
        name = frappe.db.exists('Custom Field', {'dt': 'Lead', 'fieldname': 'finex_' + key + '_review'})
        if name:
            field = frappe.get_doc('Custom Field', name)
            options = 'Not Verified\nIn Progress\nVerified\nRejected\nNot Applicable'
            if field.options != options:
                field.options = options
                field.save(ignore_permissions=True)
    frappe.clear_cache(doctype='Lead')

@frappe.whitelist(methods=['POST'])
def set_status(lead,key,status):
    if not set(frappe.get_roles()) & {'System Manager','FINEX Reviewer'}: frappe.throw('Reviewer role required',frappe.PermissionError)
    if key not in REVIEWS or status not in ('Not Verified','In Progress','Verified','Rejected','Not Applicable'): frappe.throw('Invalid status')
    doc=frappe.get_doc('Lead',lead)
    doc.check_permission('write')
    if not doc.get('finex_'+key): frappe.throw('Document missing')
    doc.set('finex_'+key+'_review',status)
    doc.save(ignore_permissions=True)
    return status
