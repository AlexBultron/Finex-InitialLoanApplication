frappe.ui.form.on('Lead',{refresh(frm){if(frm.is_new())return; if(frm.doc.finex_link)frm.add_custom_button('Copy application link',()=>navigator.clipboard.writeText(frm.doc.finex_link)); frm.add_custom_button('Check BIR',()=>window.open('https://orus.bir.gov.ph/search/tinverification','_blank','noopener,noreferrer')); frm.add_custom_button('Check SEC',()=>window.open('https://checkwithsec.sec.gov.ph/check-with-sec/index','_blank','noopener,noreferrer')); if(frm.doc.finex_opportunity)frm.add_custom_button('Open Opportunity',()=>frappe.set_route('Form','Opportunity',frm.doc.finex_opportunity));}});

(() => {
 const docs = {birth_certificate:'Birth Certificate',valid_id_1:'Valid ID 1',valid_id_2:'Valid ID 2',bank_statements:'Bank Statements',itr:'Income Tax Return (ITR)',ar_report:'Accounts Receivable Report',stock_report:'Stock Report'};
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
  $('<p>').text('Review client requirements. Save the Lead to apply changes.').appendTo(box);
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
   if(file){try{const url=new URL(file,location.origin);if(url.origin===location.origin&&url.pathname.startsWith('/private/files/')){
    $('<a class="fxv-action" target="_blank" rel="noopener noreferrer" title="View document" aria-label="View document">').attr('href',url.href).text('◉').appendTo(attachment);
    $('<a class="fxv-action" download title="Download document" aria-label="Download document">').attr('href',url.href).text('↓').appendTo(attachment);
   }}catch(e){}}
   const right=$('<div>').appendTo(row), pill=$('<div>').addClass('fxv-status '+(states[status]||states['Not Verified'])[0]).appendTo(right);
   $('<span>').text((states[status]||states['Not Verified'])[1]).appendTo(pill);
   const select=$('<select>').attr('aria-label',docs[k]+' verification status').appendTo(pill);
   Object.keys(states).forEach(s=>$('<option>').val(s).text(s).appendTo(select)); select.val(status);
   const control=frm.get_field(review); const role=frappe.user.has_role('System Manager')||frappe.user.has_role('FINEX Reviewer');
   const writable=frm.perm?.some(p=>Number(p.permlevel||0)===Number(control.df.permlevel||0)&&p.write);
   select.prop('disabled',!file||!role||!writable||!frm.has_perm('write')||!!control.df.read_only);
   select.on('change',async function(){try{await frm.set_value(review,this.value);render(frm);}catch(e){render(frm);frappe.msgprint('Unable to update verification.');}});
   frm.toggle_display(field,false);frm.toggle_display(review,false);
  }
  $('<small>').text('Confidential documents · Authorized personnel only').appendTo(box);
 }
 frappe.ui.form.on('Lead',{refresh:render,after_save:render});
})();
