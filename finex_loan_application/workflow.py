import hashlib, secrets
from urllib.parse import quote
import frappe
from frappe.utils import now_datetime, add_days, get_url
from finex_loan_application.setup import REVIEWS

def validate(doc, method=None):
    old=doc.get_doc_before_save()
    if doc.get('qualification_status') == 'In Process' and doc.finex_stage == 'New Lead':
        doc.finex_stage='Contacted'
    if doc.finex_stage=='Collect Requirements' and (not old or old.finex_stage!='Collect Requirements') and doc.finex_submission!='Under Review':
        token=secrets.token_urlsafe(32)
        doc.finex_token_hash=hashlib.sha256(token.encode()).hexdigest()
        doc.finex_expires=add_days(now_datetime(),7)
        doc.finex_link=get_url('/initial-document')+'?token='+quote(token)
        doc.finex_submission='Pending'
    from .verification import KEYS, synchronize
    synchronize(doc,old)
    if old:
        for key in set(REVIEWS)-set(KEYS.values()):
            field='finex_'+key+'_review'
            if doc.get(field)!=old.get(field):
                if not (doc.flags.finex_client_submission and doc.get(field) == 'Not Verified') and not set(frappe.get_roles()) & {'System Manager','FINEX Reviewer'}:
                    frappe.throw('Only authorized reviewers can verify documents')
                i=next((i for i,k in KEYS.items() if k==key),None)
                if doc.get(field)=='Verified' and not (any(evidence(doc,i)) if i else doc.get('finex_'+key)):
                    frappe.throw('Missing requirement: '+key)
                doc.finex_review_log=(doc.finex_review_log or '')+'\n'+str(now_datetime())+' '+frappe.session.user+' '+key+': '+str(doc.get(field))
    if doc.finex_stage=='Qualified':
        if doc.finex_submission!='Under Review': frappe.throw('Client submission required')
        if doc.get('finex_redesign_data'):
            if doc.finex_ci_status!='Success': frappe.throw('Complete CI compliance first')
            from .redesign import state, required as is_required
            from .requirements import GROUPS, CLIENT_IDS
            values=state(doc).get('values',{})
            for item in GROUPS[doc.finex_industry_group]['requirements']:
                if item['id'] in CLIENT_IDS and is_required(item,values) and item['id'] not in ('E01','E02','E06','E08') and doc.get('finex_req_'+item['id'].lower()+'_review')!='Verified': frappe.throw('Verify: '+item['name'])
            return
        required=['birth_certificate','valid_id_1','valid_id_2','bir_tin']
        if any(doc.get('finex_'+k+'_review')!='Verified' for k in required): frappe.throw('Verify identity and TIN first')
        if not any(doc.get('finex_'+k) and doc.get('finex_'+k+'_review')=='Verified' for k in ['sec_number','dti_bnn','cda_number']): frappe.throw('Verify applicable business registration')
        if not any(doc.get('finex_'+k+'_review')=='Verified' for k in ['bank_statements','itr']): frappe.throw('Verify at least one financial document')

def opportunity(doc, method=None):
    if doc.finex_stage!='Qualified' or doc.finex_opportunity: return
    name=frappe.db.get_value('Opportunity',{'opportunity_from':'Lead','party_name':doc.name},'name')
    if not name:
        opp=frappe.get_doc(dict(doctype='Opportunity',opportunity_from='Lead',party_name=doc.name,company=doc.get('company') or frappe.defaults.get_user_default('Company')))
        opp.insert()
        name=opp.name
    doc.db_set('finex_opportunity',name,update_modified=False)
