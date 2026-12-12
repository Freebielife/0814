let catalogue = JSON.parse(document.getElementById('catalog-data').textContent);
let tokens = catalogue.tokens;
const catalogUrl = catalogue.catalogUrl;
const $ = id => document.getElementById(id);
const fmt = (n, opts={}) => n==null||!Number.isFinite(n)?'—':new Intl.NumberFormat('ru-RU',opts).format(n);
const amount = n => fmt(n,{notation:'compact',maximumFractionDigits:2});
const price = n => fmt(n,{maximumSignificantDigits:5});
const percent = n => n==null?'—':`${n>0?'+':''}${fmt(n,{minimumFractionDigits:2,maximumFractionDigits:2})}%`;
const fresh = t => t.asOf && Date.now()/1000-t.asOf<7200 && Date.now()/1000-t.lastTrade<86400;
const movement = t => fresh(t)&&Number.isFinite(t.change);
function el(tag, text, cls){const x=document.createElement(tag);if(text!=null)x.textContent=text;if(cls)x.className=cls;return x}
function external(url, text, cls){const a=el('a',text,cls);a.href=url;a.target='_blank';a.rel='noopener noreferrer';return a}
function dialog(title, text, links=[]){$('dialogTitle').textContent=title;$('dialogText').textContent=text;const target=$('dialogLinks');target.replaceChildren(...links);$('notice').showModal()}
$('closeDialog').onclick=()=>$('notice').close();
function graph(t){const a=t.series||[], valid=a.filter(x=>Number.isFinite(x));if(valid.length<2||!movement(t))return el('span','—','muted');const min=Math.min(...valid),max=Math.max(...valid),scale=max-min||1;const ns='http://www.w3.org/2000/svg';const svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 104 30');svg.setAttribute('class','spark');svg.setAttribute('role','img');svg.setAttribute('aria-label','Наблюдаемая цена к TON за 24 часа');const line=document.createElementNS(ns,'polyline');line.setAttribute('points',a.map((v,i)=>Number.isFinite(v)?`${i*104/Math.max(1,a.length-1)},${max===min?15:27-(v-min)/scale*24}`:'').filter(Boolean).join(' '));line.setAttribute('fill','none');line.setAttribute('stroke',t.change<0?'#ff8d9e':'#61deb1');line.setAttribute('stroke-width','1.8');svg.append(line);return svg}
function row(t){const a=t.domain?external(t.domain,null,'row'):el('button',null,'row pending');if(!t.domain){a.type='button';a.onclick=()=>dialog(t.symbol,'Адрес TON-сайта ещё не внесён в каталог. Исходный проект доступен на GitHub.',[external(`https://github.com/Freebielife/${t.repo}`,'GitHub','btn')])}a.setAttribute('aria-label',t.domain?`Открыть ${t.symbol} в новой вкладке`:`${t.symbol}: ожидает адреса`);const token=el('span',null,'token');const coin=el('span',null,'coin');coin.style.setProperty('--coin','#263d60');if(t.logo){const img=el('img');img.src=t.logo;img.alt='';img.loading='lazy';coin.append(img)}else coin.textContent=t.symbol.slice(0,1);const name=el('span');name.append(el('strong',t.symbol),el('small',t.name),el('small',t.domain?new URL(t.domain).hostname:'Адрес ожидается',t.domain?'domain-live':'domain-pending'));token.append(coin,name);const cap=el('span',amount(t.valuation));cap.append(el('small',t.price!=null?`${price(t.price)} TON`:'—','mobileprice'));if(t.asOf&&!fresh(t)){const age=Math.max(0,Math.round((Date.now()/1000-t.asOf)/3600));cap.append(el('small',`${age} ч назад`,'stale-label'));cap.title='Последние доступные данные; не текущая цена'}const cl=t.change<0?'negative':'positive';a.append(token,cap,el('span',price(t.price),fresh(t)?'':'muted'),el('span',null,'chart-cell'),el('span',movement(t)?percent(t.change):'—',`change ${movement(t)?cl:'muted'}`));a.children[3].append(graph(t));return a}
function render(){const q=$('search').value.toLowerCase().trim(), filter=$('filter').value;const found=tokens.filter(t=>`${t.symbol} ${t.name} ${t.repo} ${t.domain||''} ${t.master||''}`.toLowerCase().includes(q)&&(filter==='all'||(filter==='published'?Boolean(t.domain):!t.domain)));found.sort((a,b)=>(b.valuation??-1)-(a.valuation??-1)||a.symbol.localeCompare(b.symbol));$('count').textContent=`Показано ${found.length} из ${tokens.length}`;$('rows').replaceChildren(...found.map(row));if(!found.length)$('rows').append(el('div','Ничего не найдено.','empty'))}
function leader(id, list){const node=$(id);node.replaceChildren();if(!list.length){node.append(el('p','Нет подтверждённых свежих данных','cardnote'));return}for(const t of list){const line=el('div',null,'cardline');const label=t.domain?external(t.domain,t.symbol):el('b',t.symbol);line.append(label,el('b',percent(t.change),t.change<0?'negative':'positive'));node.append(line)}}
function summary(){const valid=tokens.filter(movement), up=valid.filter(t=>t.change>0).sort((a,b)=>b.change-a.change), down=valid.filter(t=>t.change<0).sort((a,b)=>a.change-b.change), hot=valid.filter(t=>Math.abs(t.change)>=50).sort((a,b)=>Math.abs(b.change)-Math.abs(a.change));leader('hot',hot.slice(0,3));leader('up',up.slice(0,3));leader('down',down.slice(0,3));$('total').textContent=tokens.length;$('published').textContent=tokens.filter(t=>t.domain).length;$('risen').textContent=up.length;$('fallen').textContent=down.length;$('missing').textContent=tokens.length-valid.length;$('updated').textContent=new Date(catalogue.generatedAt*1000).toLocaleString('ru-RU',{timeZone:'Europe/Chisinau'});render()}
$('search').addEventListener('input',render);$('filter').addEventListener('change',render);
document.querySelectorAll('[data-action]').forEach(b=>b.onclick=()=>{switch(b.dataset.action){case 'add':dialog('Добавить обсерваторию','Пришли автору адрес контракта токена, официальные ссылки, логотип и контакт команды.',[external('https://t.me/i1613','Написать автору','btn primary')]);break;case 'change':dialog('Предложить изменение','Укажи название токена, описание изменения и подтверждающие ссылки.',[external('https://t.me/i1613','Написать автору','btn primary')]);break;case 'wallet':dialog('Поддержка автора','Адрес автора: 1613.ton. Введи его вручную в своём кошельке и проверь получателя перед любым переводом.',[external('https://tonviewer.com/1613.ton','Проверить адрес','btn')]);break;}});
summary();
// One compact aggregate request, not fifty separate snapshot requests from each visitor.
async function refresh(){
  if(!catalogUrl)return;
  const controller=typeof AbortController==='function'?new AbortController():null;
  const timer=controller?setTimeout(()=>controller.abort(),15000):null;
  try{
    const response=await fetch(catalogUrl,{cache:'no-store',...(controller?{signal:controller.signal}:{})});
    if(!response.ok)throw Error('unavailable');
    const next=await response.json(), known=new Map(tokens.map(t=>[t.repo,t]));
    if(!Number.isFinite(next.generatedAt)||next.generatedAt<catalogue.generatedAt||!Array.isArray(next.tokens)||next.tokens.length!==known.size)throw Error('invalid or older');
    if(next.generatedAt===catalogue.generatedAt){summary();$('refreshState').textContent='Снимок актуален на GitHub';return}
    const valid=next.tokens.every(t=>known.has(t.repo)&&(!known.get(t.repo).master||t.master===known.get(t.repo).master)&&(!t.domain||/^https?:\/\/[a-z0-9.-]+\.ton(?:\.run)?(?:\/[^\s]*)?$/i.test(t.domain)));
    if(!valid||new Set(next.tokens.map(t=>t.repo)).size!==known.size)throw Error('invalid catalogue');
    tokens=next.tokens; catalogue={...next,catalogUrl};summary();$('refreshState').textContent='Данные обновлены';
  }catch(error){$('refreshState').textContent='Показан последний доступный снимок'}
  finally{if(timer!==null)clearTimeout(timer)}
}
if(catalogUrl){refresh();setInterval(()=>{if(!document.hidden)refresh()},300000);document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh()})}
