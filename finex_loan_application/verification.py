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
