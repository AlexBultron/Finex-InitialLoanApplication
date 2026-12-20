frappe.ui.form.on('Lead',{refresh(frm){if(frm.is_new())return; if(frm.doc.finex_link)frm.add_custom_button('Copy application link',()=>navigator.clipboard.writeText(frm.doc.finex_link)); frm.add_custom_button('Check BIR',()=>window.open('https://orus.bir.gov.ph/search/tinverification','_blank','noopener,noreferrer')); frm.add_custom_button('Check SEC',()=>window.open('https://checkwithsec.sec.gov.ph/check-with-sec/index','_blank','noopener,noreferrer')); if(frm.doc.finex_opportunity)frm.add_custom_button('Open Opportunity',()=>frappe.set_route('Form','Opportunity',frm.doc.finex_opportunity));}});

(() => {
 const docs = {birth_certificate:'Birth Certificate',valid_id_1:'Valid ID 1',valid_id_2:'Valid ID 2',bank_statements:'Bank Statements',itr:'Income Tax Return (ITR)',ar_report:'Accounts Receivable Report',stock_report:'Stock Report'};
 Object.assign(docs,{"req_e01": "Loan Application Form", "req_e02": "Data Privacy Consent (Signed)", "req_e03": "Valid IDs", "req_e04": "Proof of Address - Business", "req_e05": "Proof of Address - Borrowers", "req_e06": "Credit Life Insurance Application", "req_e07": "DTI / SEC Registration", "req_e08": "Articles and By-Laws", "req_e09": "GIS", "req_e10": "Mayor's Permit", "req_e11": "BIR Form 2303", "req_e12": "Barangay Permit", "req_e13": "Business Profile", "req_e14": "Audited Financial Statements (2023, 2024, 2025)", "req_e15": "ITR (2023, 2024, 2025)", "req_e16": "Existing Loan Schedule", "req_e17": "Bank Account & Authorised Signatory Disclosure Form", "req_e18": "Bank Statements (newest to oldest)", "req_c01": "In-House Financial Statements (2025)", "req_c02": "Interim Financial Statements (Q1-Q4)", "req_c03": "Aging Receivables", "req_c04": "Aging Payables", "req_c05": "Trade References", "req_c06": "Purchase Orders", "req_c07": "Contracts / Award Letter(s)", "req_c08": "Sales Invoices", "req_c09": "Secretary's Certificate / Board Resolution"});
 const states = {'Not Verified':['gray','○'],'In Progress':['orange','◷'],'Verified':['green','✓'],'Rejected':['red','×'],'Not Applicable':['gray','−']};
 function render(frm) {
  const panel = frm.get_field('finex_verification_panel'); if (!panel) return;
  const root = panel.$wrapper.empty();
  if (frm.is_new()) return root.text('Save this Lead first.');
  const keys = Object.keys(docs).filter(k => Object.prototype.hasOwnProperty.call(frm.doc,'finex_'+k+'_review'));
  const uploaded = keys.filter(k=>frm.doc['finex_'+k]);
  const count = s=>uploaded.filter(k=>(frm.doc['finex_'+k+'_review']||'Not Verified')===s).length;
  const pct = uploaded.length?Math.round(count('Verified')/uploaded.length*100):0;
  const box = $('<div class="fxv-panel">').appendTo(root);
  $('<h3>').text('Documents Review').appendTo(box);
  $('<p>').text('Review client requirements. Changes save immediately. Save other Lead edits first.').appendTo(box);
  const stats=$('<div class="fxv-stats">').appendTo(box);
  for(const s of ['Not Verified','In Progress','Verified']) {const item=$('<div>').addClass('fxv-stat '+states[s][0]).appendTo(stats); $('<strong>').text(states[s][1]+' '+count(s)).appendTo(item); $('<span>').text(s).appendTo(item);}
  $('<p>').text('Uploaded document verification · '+pct+'%').appendTo(box);
  $('<div class="fxv-progress">').append($('<div>').css('width',pct+'%')).appendTo(box);
  const list=$('<div class="fxv-list">').appendTo(box);
  const heading=$('<div class="fxv-row fxv-heading">').appendTo(list); $('<span>').text('DOCUMENT / ATTACHMENT').appendTo(heading); $('<span>').text('VERIFICATION STATUS').appendTo(heading);
  for(const k of keys){
   const field='finex_'+k, review=field+'_review', file=frm.doc[field], status=frm.doc[review]||'Not Verified';
   const row=$('<div class="fxv-row">').appendTo(list), left=$('<div class="fxv-left">').appendTo(row);
   $('<strong>').text('▤  '+docs[k]).appendTo(left);
   const attachment=$('<div class="fxv-attachment">').appendTo(left);
   $('<span>').text(file?file.split('/').pop():'No file uploaded').appendTo(attachment);
   let saved={};try{saved=JSON.parse(frm.doc.finex_redesign_data||'{}')}catch(e){};const all=[...new Set([...(saved.files?.[k.replace('req_','').toUpperCase()]||[]),...(file?[file]:[])])];for(const file of all){try{const url=new URL(file,location.origin);if(url.origin===location.origin&&url.pathname.startsWith('/private/files/')){
    $('<a class="fxv-action" target="_blank" rel="noopener noreferrer" title="View document" aria-label="View document">').attr('href',url.href).text('View '+file.split('/').pop()).appendTo(attachment);
    $('<a class="fxv-action" download title="Download document" aria-label="Download document">').attr('href',url.href).text('↓').appendTo(attachment);
   }}catch(e){}}
   const right=$('<div>').appendTo(row), pill=$('<div>').addClass('fxv-status '+(states[status]||states['Not Verified'])[0]).appendTo(right);
   $('<span>').text((states[status]||states['Not Verified'])[1]).appendTo(pill);
   const select=$('<select>').attr('aria-label',docs[k]+' verification status').appendTo(pill);
   Object.keys(states).forEach(s=>$('<option>').val(s).text(s).appendTo(select)); select.val(status);
   const control=frm.get_field(review); const role=frappe.user.has_role('System Manager')||frappe.user.has_role('FINEX Reviewer');
   const writable=frm.perm?.some(p=>Number(p.permlevel||0)===0&&p.write);
   select.prop('disabled',!file||!role);
   select.on('change',async function(){try{if(frm.is_dirty()) throw Error('Save the Lead first'); await frappe.call({method:'finex_loan_application.verification.set_status',args:{lead:frm.doc.name,key:k,status:this.value}});await frm.reload_doc();}catch(e){render(frm);frappe.msgprint('Unable to update verification.');}});
   frm.toggle_display(field,false);frm.toggle_display(review,false);
  }
  $('<small>').text('Confidential documents · Authorized personnel only').appendTo(box);
 }
 frappe.ui.form.on('Lead',{refresh:render,after_save:render});
})();
frappe.ui.form.on('Lead',{async refresh(frm){if(frm.is_new())return;const ready=await frappe.call({method:'finex_loan_application.ci.available',args:{lead:frm.doc.name}});if(!ready.message)return;frm.add_custom_button('CI Verification',()=>{
 frappe.prompt([{fieldname:'ci_id',label:'CI ID Number',fieldtype:'Data',reqd:1}],async values=>{try{await frappe.call({method:'finex_loan_application.ci.access',args:{lead:frm.doc.name,ci_id:values.ci_id}});open_ci(values.ci_id);}catch(e){frappe.msgprint('CI access denied. Check your assigned account and ID.');}},'CI Verification','Continue');
 function open_ci(ci_id){const d=new frappe.ui.Dialog({title:'CI Verification',fields:[{fieldname:'ci_id',label:'CI ID Number',fieldtype:'Data',reqd:1,default:ci_id,read_only:1},{fieldname:'evidence',fieldtype:'HTML'}],primary_action_label:'Save CI report',primary_action:async()=>{if(frm.is_dirty())return frappe.msgprint('Save the Lead first');const body=new FormData();body.set('lead',frm.doc.name);body.set('ci_id',d.get_value('ci_id'));const root=d.fields_dict.evidence.$wrapper[0];for(const el of root.querySelectorAll('input,select')){if(el.type==='file'){if(el.files[0])body.set(el.name,el.files[0]);}else body.set(el.name,el.value);}try{const res=await fetch('/api/method/finex_loan_application.ci.save',{method:'POST',body,headers:{'X-Frappe-CSRF-Token':frappe.csrf_token}});const data=await res.json();if(!res.ok||!data.message)throw Error();d.hide();await frm.reload_doc();}catch(e){frappe.msgprint('CI save failed. Check your assigned ID, permissions and evidence.');}}});
 const root=d.fields_dict.evidence.$wrapper;root.html(`<p>Sign in using your assigned CI account. Download, complete and upload each report.</p>${[['v03','Business verification','business'],['v04','Residence verification','residence'],['v05','BPLO and Barangay verification','bplo']].map(([id,label,file])=>`<p>${label} · <a target="_blank" rel="noopener" href="/assets/finex_loan_application/forms/${file}.pdf">Template</a><input class="form-control" type="file" name="ci_${id}" accept=".pdf,.jpg,.png"></p>`).join('')}<p>Geo-tagged photo<input class="form-control" type="file" name="ci_v06" accept="image/*" capture="environment"></p><button type="button" class="btn btn-default" id="fx-gps">Capture location</button><p>Latitude <input class="form-control" name="latitude" type="number" step="any"></p><p>Longitude <input class="form-control" name="longitude" type="number" step="any"></p><button type="button" class="btn btn-default" id="fx-map">Open Google Maps</button><p>Compliance File Review Certification<select class="form-control" name="status"><option>In Progress</option><option>Success</option><option>Denied</option></select></p>`);
 root.find('#fx-gps').on('click',()=>{if(!navigator.geolocation)return frappe.msgprint('Location unavailable');navigator.geolocation.getCurrentPosition(pos=>{root.find('[name=latitude]').val(pos.coords.latitude);root.find('[name=longitude]').val(pos.coords.longitude);},()=>frappe.msgprint('Allow location access over HTTPS.'));});root.find('#fx-map').on('click',()=>{const a=root.find('[name=latitude]').val(),b=root.find('[name=longitude]').val();if(a&&b)window.open('https://www.google.com/maps/search/?api=1&query='+encodeURIComponent(a+','+b),'_blank','noopener,noreferrer');});d.show();}});}});
