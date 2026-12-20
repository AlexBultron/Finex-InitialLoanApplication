import frappe
from frappe.utils import now_datetime
from frappe.utils.file_manager import save_file
from finex_loan_application.requirements import CI_FILES


def authorize(lead, ci_id):
    allowed={f'FLSC-CI-{i:03}' for i in range(1,6)}
    mapping=frappe.conf.get('finex_ci_users') or {}
    if ci_id not in allowed or mapping.get(ci_id)!=frappe.session.user or frappe.session.user=='Guest':
        frappe.throw('Unauthorized CI ID',frappe.PermissionError)
    doc=frappe.get_doc('Lead',lead)
    doc.check_permission('write')
    from .redesign import ci_ready
    if not ci_ready(doc): frappe.throw('Complete and save the digital Loan Application Form first')
    return doc

@frappe.whitelist(methods=['POST'])
def available(lead):
    doc=frappe.get_doc('Lead',lead)
    doc.check_permission('read')
    from .redesign import ci_ready
    return ci_ready(doc)

@frappe.whitelist(methods=['POST'])
def access(lead, ci_id):
    authorize(lead,ci_id)
    return True

@frappe.whitelist(methods=['POST'])
def save(lead, ci_id, latitude=None, longitude=None, status='In Progress'):
    doc=authorize(lead,ci_id)
    if status not in ('In Progress','Success','Denied'): frappe.throw('Invalid status')
    for key in CI_FILES:
        upload=frappe.request.files.get(key)
        if not upload or not upload.filename: continue
        data=upload.stream.read(10*1024*1024+1)
        ext='pdf' if data.startswith(b'%PDF-') else 'jpg' if data.startswith(b'\xff\xd8\xff') else 'png' if data.startswith(b'\x89PNG\r\n\x1a\n') else None
        if not ext or len(data)>10*1024*1024 or (key=='ci_v06' and ext=='pdf'): frappe.throw('Invalid attachment')
        doc.set('finex_'+key,__import__('finex_loan_application.redesign',fromlist=['store']).store(doc,CI_FILES[key],data,ext,'finex_'+key))
    if latitude not in (None,'') or longitude not in (None,''):
        try: lat,lon=float(latitude),float(longitude)
        except (ValueError,TypeError): frappe.throw('Invalid coordinates')
        if not (-90<=lat<=90 and -180<=lon<=180): frappe.throw('Invalid coordinates')
        doc.finex_ci_location=f'{lat},{lon}'
    if status=='Success' and (not all(doc.get('finex_'+k) for k in CI_FILES) or not doc.finex_ci_location): frappe.throw('Complete CI evidence first')
    doc.finex_ci_status=status
    doc.finex_ci_log=(doc.finex_ci_log or '')+'\n'+str(now_datetime())+' '+frappe.session.user+' '+ci_id+' '+status
    doc.save(ignore_permissions=True)
    return status
