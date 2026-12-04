// Normalize historical KIZILKAN labels without discarding old values.
function fixHours(record) {
    return { ...record, hours: calculateKizilkan(record.customers || []) };
}

// Same positional variant rule as kizilkan.py; the server recalculates on save/export.
function calculateKizilkan(customers) {
    const rows = ['6x5x6', '8x6x8'].map(label => ({label, values: Array(10).fill(0)}));
    for (const customer of customers) {
        const name = customer.name.replaceAll('ı', 'I').toUpperCase().normalize('NFKD').replace(/\p{M}/gu, '');
        if (!name.includes('KIZILKAN')) continue;
        for (const product of customer.products) {
            const parts = product.code.trim().split('.');
            const index = /^\d+$/.test(parts[0]) ? hours.indexOf(String(Number(parts[0]))) : -1;
            const variant = parts.slice(4, 6).join('.');
            const row = ['0600.0500', '0800.0600'].indexOf(variant);
            const qty = Number(String(product.qty).replace(',', '.'));
            if (index >= 0 && row >= 0 && Number.isSafeInteger(qty) && qty > 0) rows[row].values[index] += qty;
        }
    }
    return rows;
}
let catalogs = {customers: [], products: []};
let pendingCatalog = {customers: new Set(), products: new Set()};
function dropdown(kind, value, attrs) {
    const options = [...new Set([...catalogs[kind], ...(value ? [value] : [])])];
    return `<select ${attrs} ${body.locked ? 'disabled' : ''}><option value="">Seçiniz</option><option value="__new__">+ Yeni seçenek ekle…</option>${options.map(name => `<option value="${esc(name)}" ${name === value ? 'selected' : ''}>${esc(name)}</option>`).join('')}</select>`;
}
function refreshKizilkan() {
    body.hours = calculateKizilkan(body.customers);
    const target = $('kizilkan-values');
    if (target) target.innerHTML = body.hours.map(row => `<tr><td><strong>${row.label}</strong></td>${row.values.map(v => `<td class="num">${v}</td>`).join('')}</tr>`).join('');
}
async function openCatalog(kind) {
    const dlg = $('catalog-dialog');
    $('catalog-title').textContent = kind === 'customers' ? 'Müşteri listesi' : 'Ürün listesi';
    function show() {
        $('catalog-items').replaceChildren();
        for (const name of catalogs[kind]) {
            const row = document.createElement('div'); row.className = 'catalog-row';
            const text = document.createElement('span'); text.textContent = name;
            const remove = document.createElement('button'); remove.textContent = 'Sil'; remove.className = 'danger';
            remove.onclick = async () => { if (confirm('Seçenek listeden kaldırılsın mı? Geçmiş sevkiyatlar korunur.')) await change(name, false); };
            row.append(text, remove); $('catalog-items').append(row);
        }
    }
    async function change(name, active) {
        try {
            catalogs = await api('/api/catalog', {method:'PUT', headers:{'Content-Type':'application/json'}, body:JSON.stringify({kind,name,active})});
            $('catalog-name').value = ''; show(); render();
        } catch (error) { alert(error.message); }
    }
    $('catalog-add').onclick = () => { const name = $('catalog-name').value.trim(); if (name) change(name, true); };
    catalogs = await api('/api/catalog'); show(); dlg.showModal();
}
const $ = id => document.getElementById(id);
const esc = x => String(x ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmt = x => Number(x || 0).toLocaleString('tr-TR', { maximumFractionDigits: 2, minimumFractionDigits: 2 });
const n = x => Number(String(x || 0).replace(',', '.')) || 0;
const today = new Date();
const iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const label = d => d.split('-').reverse().join('.');
let date = iso(today), month = date.slice(0, 7), body, rev = 0, dirty = false, summary = false, listing = [], busy = false;
const blank = () => ({ name: '', udt: '', currency: 'EUR', panelkg: '0', postkg: '0', panelprice: '0', invoice: '0', products: [] });
const product = () => ({ code: '', type: '', qty: '', group: 'panel' });
const hours = ['630', '830', '1030', '1230', '1430', '1630', '1830', '2030', '2230', '2430'];
async function api(url, opts) { let r = await fetch(url, opts); let x = await r.json(); if (!r.ok)
    throw Error(x.error || 'İşlem başarısız'); return x; }
function status(t, error = false) { $('status').textContent = t; $('status').className = error ? 'error' : ''; }
function changed() { updateWeights(); dirty = true; status('Kaydedilmemiş değişiklikler var'); metrics(calc()); refreshKizilkan(); }
function calc() { let t = { EUR: 0, USD: 0, GBP: 0, panelkg: 0, postkg: 0, panelEUR: 0, panelUSD: 0, panelGBP: 0 }; for (let a of body.customers) {
    t[a.currency] += n(a.invoice);
    t["panel" + a.currency] += n(a.panelprice);
    t.panelkg += n(a.panelkg);
    t.postkg += n(a.postkg);
} return t; }
function metrics(t) { $('metrics').innerHTML = [['Toplam panel tutarı ($)', 'panelUSD', ' $'], ['Toplam panel tutarı (€)', 'panelEUR', ' €'], ['Toplam tutar (€)', 'EUR', ' €'], ['Toplam tutar ($)', 'USD', ' $'], ['Toplam panel tutarı (£)', 'panelGBP', ' £'], ['Toplam tutar (£)', 'GBP', ' £'], ['Panel ağırlığı', 'panelkg', ' kg'], ['Direk ağırlığı', 'postkg', ' kg']].map(([l, k, u]) => `<div class="metric"><small>${l}</small><strong>${fmt(t[k])}${u}</strong></div>`).join(''); }
async function refresh() { listing = await api('/api/month/' + month); $('days').innerHTML = listing.map(x => `<button class="nav ${!summary && x.day === date ? 'active' : ''}" data-day="${x.day}">${label(x.day)}<span class="dot">${x.locked ? '🔒' : x.saved ? '●' : ''}</span></button>`).join(''); $('summary').classList.toggle('active', summary); }
function guard() { return !dirty || confirm('Kaydedilmemiş değişiklikler var. Kaydetmeden geçilsin mi?'); }
async function load(d) { pendingCatalog = {customers: new Set(), products: new Set()}; catalogs = await api('/api/catalog'); date = d; summary = false; let x = await api('/api/day/' + d); body = fixHours(x.body); rev = x.rev; dirty = false; await refresh(); render(); }
function field(a, i, k, l) { return `<div><label>${l}</label><input data-i="${i}" data-k="${k}" value="${esc(a[k])}" ${body.locked ? 'disabled' : ''}></div>`; }
function render() { if (summary) {
    renderSummary();
    return;
} updateWeights(); $('title').textContent = label(date) + ' • Günlük sevkiyat'; status(body.locked ? 'Gün kilitli' : dirty ? 'Kaydedilmemiş değişiklikler var' : rev ? 'Kayıt güncel' : 'Yeni gün'); metrics(calc()); $('actions').innerHTML = `<button data-action="history">Geçmiş</button><button data-action="lock">${body.locked ? 'Kilidi aç' : 'Günü kilitle'}</button><button class="primary" data-action="save" ${body.locked ? 'disabled' : ''}>Kaydet</button><button class="green" data-action="export">Tek günlük Excel</button><button class="green" data-action="through">Ay başından bu güne Excel</button><button class="green" data-action="dailyreportexcel">Günlük sevk raporu Excel</button><button data-action="dailyreportpdf">Günlük sevk raporu PDF</button>`; let dis = body.locked ? 'disabled' : ''; $('content').innerHTML = body.customers.map((a, i) => `
<section class="panel">
<div class="panelhead"><h2>${i + 1}. ${esc(a.name || 'Yeni müşteri')}</h2><button class="danger" data-action="remove" data-i="${i}" ${dis}>Müşteriyi sil</button></div>
<div class="fields"><div><label>Müşteri adı</label>${dropdown('customers', a.name, `data-i="${i}" data-k="name"`)}</div>${field(a, i, 'udt', 'UDT / Sipariş no')}<div><label>Para birimi</label><select data-i="${i}" data-k="currency" ${dis}>${['EUR', 'USD', 'GBP'].map(v => `<option ${a.currency === v ? 'selected' : ''}>${v}</option>`).join('')}</select></div></div>
<div class="tablewrap"><table>
<thead><tr><th style="width:43%">Ürün kodu</th><th>Ürün adı</th><th style="width:12%">Miktar</th><th>Grup</th><th></th></tr></thead>
<tbody>${a.products.map((p, j) => `<tr>${['code', 'type', 'qty'].map(k => `<td>${k === 'type' ? dropdown('products', p[k], `data-i="${i}" data-j="${j}" data-k="${k}"`) : `<input data-i="${i}" data-j="${j}" data-k="${k}" value="${esc(p[k])}" ${dis}>`}</td>`).join('')}<td><select data-i="${i}" data-j="${j}" data-k="group" ${dis}><option value="panel" ${p.group === 'panel' ? 'selected' : ''}>Panel</option><option value="post" ${p.group === 'post' ? 'selected' : ''}>Direk</option></select></td><td><button class="danger" data-action="rowremove" data-i="${i}" data-j="${j}" ${dis}>×</button></td></tr>`).join('')}</tbody></table></div><div class="toolbar" style="margin-top:10px"><button data-action="rowadd" data-i="${i}" ${dis}>+ Ürün satırı</button><button data-action="paste" data-i="${i}" ${dis}>Excel satırlarını yapıştır</button></div>
<div class="fields weights">${field(a, i, 'panelkg', 'Panel ağırlığı (kg)')}${field(a, i, 'postkg', 'Direk ağırlığı (kg)')}${field(a, i, 'panelprice', 'Panel tutarı')}${field(a, i, 'invoice', 'Toplam fatura tutarı')}</div>
${a.name.toUpperCase().includes('BETAFENCE') ? `<label class="auto-option"><input type="checkbox" data-i="${i}" data-k="autoWeight" ${a.autoWeight ? 'checked' : ''} ${dis}> Panel ağırlığını ürün kodundan otomatik hesapla</label><p class="muted" id="weight-note-${i}">${esc(weightResult(a).error || 'mm → m; ölçü × ölçü × katsayı × adet')}</p>` : ''}
</section>`).join('') + `
<section class="panel"><button class="primary" data-action="add" ${dis}>+ Müşteri sevkiyatı ekle</button>
</section>
<section class="panel">
<div class="panelhead"><h2>KIZILKAN • Ölçü bazlı toplam adet</h2></div>
<div class="tablewrap"><table class="kizilkan-table">
<thead><tr><th>Ürün</th>${hours.map(h => `<th>${h}</th>`).join('')}</tr></thead>
<tbody id="kizilkan-values">${calculateKizilkan(body.customers).map(r => `<tr><td><strong>${r.label}</strong></td>${r.values.map(v => `<td class="num">${v}</td>`).join('')}</tr>`).join('')}</tbody></table></div><p class="muted">Tüm KIZILKAN yüklemelerinden otomatik hesaplanır. 0600.0500 → 6x5x6; 0800.0600 → 8x6x8. İlk kod parçası ölçü sütununu belirler.</p>
</section>`; updateWeights(); }
function renderSummary() { $('title').textContent = month + ' • Aylık özet'; status('Kayıtlı günlük verilerden otomatik hesaplanır.'); let keys = ['EUR', 'USD', 'GBP', 'panelkg', 'postkg', 'panelEUR', 'panelUSD', 'panelGBP', 'qty'], t = Object.fromEntries(keys.map(k => [k, listing.reduce((a, x) => a + n(x.totals[k]), 0)])); metrics(t); $('actions').innerHTML = '<button class="green" data-action="monthexport">Aylık Excel indir</button><button data-action="monthpdf">PDF al</button>'; $('content').innerHTML = `
<section class="panel">
<div class="tablewrap"><table class="monthly-summary-table">
<colgroup><col class="date-col"><col class="status-col">${keys.map(() => `<col>`).join('')}</colgroup>
<thead><tr><th>Tarih</th><th>Durum</th>${['Euro', 'Dolar', 'Sterlin', 'Panel kg', 'Direk kg', 'Panel €', 'Panel $', 'Panel £', 'Adet'].map(x => `<th>${x}</th>`).join('')}</tr></thead>
<tbody>${listing.map(x => `<tr><td><button data-day="${x.day}">${label(x.day)}</button></td><td>${x.locked ? 'Kilitli' : x.saved ? 'Kayıtlı' : 'Boş'}</td>${keys.map(k => `<td class="num">${x.saved ? fmt(x.totals[k]) : '—'}</td>`).join('')}</tr>`).join('')}<tr class="total"><td>TOPLAM</td><td></td>${keys.map(k => `<td class="num">${fmt(t[k])}</td>`).join('')}</tr></tbody></table></div>
</section>${monthlyKizilkan()}`; }
async function save() { if (busy)
    return false; busy = true; try {
    let duplicates = [];
    for (let a of body.customers) {
        let seen = new Set;
        for (let p of a.products) {
            let k = JSON.stringify([p.code, p.type, p.qty, p.group]);
            if (seen.has(k))
                duplicates.push(p.code);
            seen.add(k);
        }
    }
    if (duplicates.length && !confirm('Aynı ürün satırı tekrar ediyor. Yine de kaydedilsin mi?'))
        return false;
    updateWeights();
    for (const customer of body.customers) {
        if (customer.autoWeight && customer.name.toUpperCase().includes('BETAFENCE') && weightResult(customer).error) throw Error(weightResult(customer).error);
    }
    let x = await api('/api/day/' + date, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ body, rev, newCatalog: Object.fromEntries(Object.entries(pendingCatalog).map(([kind, names]) => [kind, [...names]])) }) });
    catalogs = await api('/api/catalog');
    pendingCatalog = {customers: new Set(), products: new Set()};
    body = fixHours(x.body);
    rev = x.rev;
    dirty = false;
    await refresh();
    render();
    return true;
}
catch (e) {
    status(e.message, true);
    return false;
}
finally {
    busy = false;
} }
$('content').addEventListener('input', e => { let d = e.target.dataset; if (d.k === undefined)
    return; if (d.h !== undefined) {
    let r = body.hours[+d.h];
    if (d.k === 'label')
        r.label = e.target.value;
    else
        r.values[+d.k] = e.target.value;
}
else {
    let a = body.customers[+d.i];
    if (e.target.value === '__new__') {
        const kind = d.k === 'name' ? 'customers' : 'products';
        const name = prompt('Yeni ' + (kind === 'customers' ? 'müşteri' : 'ürün') + ' adı:')?.trim();
        if (!name || name === '__new__') { render(); return; }
        if (!catalogs[kind].includes(name)) catalogs[kind].push(name);
        pendingCatalog[kind].add(name);
        e.target.value = '';
        if (d.j !== undefined) a.products[+d.j][d.k] = name; else a[d.k] = name;
        changed(); render(); return;
    }
    if (d.k === 'autoWeight') { a.autoWeight = e.target.checked; changed(); render(); return; }
    if (d.j !== undefined)
        a.products[+d.j][d.k] = e.target.value;
    else {
        a[d.k] = e.target.value;
        if (d.k === 'name' && !a.name.toUpperCase().includes('BETAFENCE')) a.autoWeight = false;
    }
} changed(); if (d.k === "name") render(); });
document.addEventListener('click', async (e) => { let el = e.target.closest('button'); if (!el)
    return; let { action: a, i, j, day } = el.dataset; i = +i; j = +j; try {
    if (day) {
        if (guard())
            await load(day);
        return;
    }
    if (!a)
        return;
    if (a === 'catalogcustomers' || a === 'catalogproducts') {
        await openCatalog(a === 'catalogcustomers' ? 'customers' : 'products');
        return;
    }
    if (a === 'save') {
        await save();
        return;
    }
    if (a === 'export' || a === 'through') {
        if (dirty && !(await save()))
            return;
        location.href = '/export/' + (a === 'through' ? 'through' : 'day') + '/' + date;
        return;
    }
    if (a === 'dailyreportexcel' || a === 'dailyreportpdf') {
        if ((dirty || !rev) && !(await save())) return;
        location.href = '/daily-report/' + (a === 'dailyreportexcel' ? 'xlsx' : 'pdf') + '/' + date;
        return;
    }
    if (a === 'monthpdf') {
        location.href = '/monthly-report/pdf/' + month;
        return;
    }
    if (a === 'monthexport') {
        location.href = '/export/month/' + month;
        return;
    }
    if (a === 'history') {
        let x = await api('/api/history/' + date);
        $('versions').innerHTML = x.length ? x.map(v => `<p><button data-action="restore" data-i="${v.id}" ${body.locked ? 'disabled' : ''}>${esc(v.created)} UTC • Geri yükle</button></p>`).join('') : '<p>Henüz geçmiş kayıt yok.</p>';
        $('history').showModal();
        return;
    }
    if (a === 'restore') {
        if (!confirm('Bu sürüm mevcut günün yerine getirilsin mi?'))
            return;
        let x = await api('/api/history/' + date);
        body = fixHours(JSON.parse(x.find(v => v.id === i).body));
        body.locked = false;
        dirty = true;
        $('history').close();
        render();
        return;
    }
    if (a === 'lock') {
        let old = body.locked;
        body.locked = !old;
        dirty = true;
        if (!(await save())) {
            body.locked = old;
            dirty = true;
        }
        return;
    }
    if (body.locked)
        return;
    if (a === 'add')
        body.customers.push(blank());
    if (a === 'remove') {
        if (!confirm('Müşteri ve ürünleri silinsin mi? Kaydedilmiş sürüm geçmişte kalır.'))
            return;
        body.customers.splice(i, 1);
    }
    if (a === 'rowadd')
        body.customers[i].products.push(product());
    if (a === 'rowremove')
        body.customers[i].products.splice(j, 1);
    if (a === 'paste') {
        let dlg = document.createElement('dialog');
        dlg.innerHTML = '<h2>Excel satırlarını yapıştır</h2><p>3 sütun: Ürün kodu, ürün adı, miktar. İsteğe bağlı 4. sütun: panel / post.</p><textarea style="width:100%;height:180px"></textarea><p><button class="primary">Ekle</button> <button>İptal</button></p>';
        document.body.append(dlg);
        dlg.showModal();
        let buttons = dlg.querySelectorAll('button');
        buttons[0].onclick = () => { let lines = dlg.querySelector('textarea').value.trim().split(/\r?\n/).filter(Boolean).map(l => l.split('\t')); if (!lines.length || lines.some(l => l.length < 3 || !l[0].trim() || !l[1].trim() || !/^\d+$/.test(l[2].trim()) || Number(l[2]) <= 0)) {
            alert('Her satırda geçerli 3 sütun ve pozitif tam sayı miktar olmalı.');
            return;
        } body.customers[i].products.push(...lines.map(l => ({ code: l[0], type: l[1], qty: l[2], group: /^(post|direk)$/i.test(l[3] || '') ? 'post' : 'panel' }))); dlg.close(); dlg.remove(); changed(); render(); };
        buttons[1].onclick = () => { dlg.close(); dlg.remove(); };
        return;
    }
    changed();
    render();
}
catch (e) {
    status(e.message, true);
} });
$('month').value = month;
$('month').onchange = async () => { if (!guard()) {
    $('month').value = month;
    return;
} month = $('month').value; if (month)
    await load(month + '-01'); };
$('summary').onclick = async () => { if (!guard())
    return; dirty = false; summary = true; await refresh(); render(); };
window.addEventListener('beforeunload', e => { if (dirty) {
    e.preventDefault();
    e.returnValue = '';
} });
api('/api/catalog').then(value => { catalogs = value; return load(date); }).catch(e => status(e.message, true));

// Weight preview mirrors the validated server-side calculation in weights.py.
function weightResult(customer) {
    let total = 0;
    for (const p of customer.products.filter(p => p.group === 'panel')) {
        if (!p.code && !p.type && !p.qty) continue;
        const parts = p.code.trim().split('.');
        const kind = p.type.toUpperCase();
        const factor = kind.includes('DOUBLE') ? {'0800.0600':7.2,'0600.0500':4.4}[parts.slice(4,6).join('.')] : kind.includes('SINGLE') ? {'0400':2.7,'0450':2.8,'0500':2.9}[parts[4]] : undefined;
        const qty = n(p.qty);
        if (!factor || !/^\d+$/.test(parts[0]) || !/^\d+$/.test(parts[1]) || Number(parts[0])<=0 || Number(parts[1])<=0 || !Number.isSafeInteger(qty) || qty<=0) return {error:'Ağırlık için ürün kodu, ürün tipi ve adet kontrol edilmeli: ' + p.code};
        total += Number(parts[0])*Number(parts[1])*factor*qty/1000000;
    }
    return {weight: Math.round(total / 10 + 1e-10) * 10};
}
function updateWeights() {
    if (!body) return;
    body.customers.forEach((customer, i) => {
        const active = customer.autoWeight && customer.name.toUpperCase().includes('BETAFENCE');
        const input = document.querySelector(`input[data-i="${i}"][data-k="panelkg"]`);
        const note = $('weight-note-'+i);
        if (input) input.readOnly = !!active;
        if (!active) return;
        const result = weightResult(customer);
        if (note) {note.textContent = result.error || 'Otomatik panel ağırlığı: '+fmt(result.weight)+' kg'; note.classList.toggle('error', !!result.error);}
        if (result.error) return;
        customer.panelkg = String(result.weight);
        if (input) input.value = customer.panelkg;
    });
}
function monthlyKizilkan() {
    const rows = ['6x5x6','8x6x8'].map((label,i) => ({label,values:hours.map((_,j)=>listing.reduce((sum,day)=>sum+Number(day.hours?.[i]?.values?.[j]||0),0))}));
    return `<section class="panel"><h2>KIZILKAN • Aylık toplam adet</h2><div class="tablewrap"><table class="kizilkan-table"><thead><tr><th>Ürün</th>${hours.map(h=>`<th>${h}</th>`).join('')}</tr></thead><tbody>${rows.map(r=>`<tr><td>${r.label}</td>${r.values.map(v=>`<td>${v}</td>`).join('')}</tr>`).join('')}</tbody></table></div></section>`;
}

$('logout').onclick = async () => {
    if (dirty && !confirm('Kaydedilmemiş değişiklikler kaybolacak. Çıkış yapılsın mı?')) return;
    await fetch('/logout', {method:'PUT', headers:{'Content-Type':'application/json'}, body:'{}'});
    dirty = false;
    location.href = '/login';
};


// Import existing monthly workbooks without replacing saved days.
$('import-excel').onclick = () => {
    if (busy || dirty) { alert('Önce mevcut değişiklikleri kaydedin.'); return; }
    $('import-file').click();
};
$('import-file').onchange = async () => {
    const input = $('import-file');
    const file = input.files[0];
    if (!file) return;
    input.value = '';
    if (file.size > 7000000) { alert('Excel dosyası en fazla 7 MB olabilir.'); return; }
    if (!confirm('Excel içindeki tüm tarihli sevkiyatlar aktarılacak. Kayıtlı günler atlanacak. Devam edilsin mi?')) return;
    busy = true;
    try {
        const data = await new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = () => resolve(reader.result.split(',')[1]);
            reader.onerror = reject;
            reader.readAsDataURL(file);
        });
        const result = await api('/api/import-excel', {method:'PUT', headers:{'Content-Type':'application/json'}, body:JSON.stringify({file:data})});
        if (result.imported.length) {
            const last = result.imported.at(-1);
            month = last.slice(0, 7);
            $('month').value = month;
            await load(last);
        }
        alert(`${result.imported.length} gün, ${result.loads} yükleme aktarıldı.\nAktarılan: ${result.imported.join(', ') || 'Yok'}\nMevcut kayıt olduğu için atlanan: ${result.skipped.join(', ') || 'Yok'}`);
    } catch (error) { alert('Aktarım hatası: ' + error.message); }
    finally { busy = false; }
};
