"""Retain the approved 0814.ton prototype and replace only illustrative content."""
import json
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parent
template=ROOT/'prototype.html'
s=template.read_text()
data=json.loads((ROOT/'catalog.json').read_text())
domains=json.loads((ROOT/'domains.json').read_text())
data['catalogUrl']=json.loads((ROOT/'settings.json').read_text()).get('catalogUrl')
assert set(domains)<=set(r['repo'] for r in data['tokens']), 'unknown repository in domains'
assert all(re.fullmatch(r'https?://[a-z0-9.-]+\.ton(?:\.run)?(?:/[^\s]*)?',url,re.I) for url in domains.values()), 'invalid TON domain URL'
for row in data['tokens']:
    row['domain']=domains.get(row['repo'])
s=s.replace('Каталог обсерваторий — макет','Каталог обсерваторий TON')
s=s.replace('<section class="events"', '<section class="events"')
events='''<section class="events" aria-label="Движения рынка"><article class="card hot"><h3>✦ Резкие движения <span class="pill">|50%| и выше</span></h3><div id="hot"></div><p class="cardnote">Изменение цены к TON</p></article><article class="card"><h3>Лидеры роста</h3><div id="up"></div></article><article class="card"><h3>Лидеры падения</h3><div id="down"></div></article></section>'''
s=re.sub(r'<section class="events".*?</section>',events,s,count=1,flags=re.S)
summary='''<section class="summary" aria-label="Сводка каталога"><span><b id="total">—</b> в каталоге</span><span><b id="published">—</b> адресов</span><span class="positive"><b id="risen">—</b> выросли</span><span class="negative"><b id="fallen">—</b> упали</span><span><b id="missing">—</b> без свежей динамики</span></section>'''
s=re.sub(r'<section class="summary".*?</section>',summary,s,count=1,flags=re.S)
s=s.replace('По убыванию капитализации','По убыванию оценки предложения').replace('12 проектов','Загрузка…').replace('Капитализация, $','Оценка, $')
s=s.replace('</label></div><div class="table">','</label><select id="filter" aria-label="Публикация"><option value="all">Все проекты</option><option value="published">С адресом</option><option value="pending">Ожидают адрес</option></select></div><div class="table">')
s=s.replace('Цена и график показаны относительно TON','Цена и график относительно TON · Сбор данных: <span id="updated">—</span> (Кишинёв)')
s=s.replace('(Кишинёв)</span>','(Кишинёв) · <span id="refreshState">Встроенный снимок</span></span>')
s=re.sub(r'<details><summary>О каталоге и данных</summary>.*?</details>', '''<details><summary>О каталоге и данных</summary><p>0814.ton — открытый каталог сети обсерваторий TON. Все проекты ведут на отдельные сайты после внесения подтверждённого адреса. Каталог остаётся открыт.</p><p>Источник чисел — публичные снимки репозиториев обсерваторий. Оценка в USD = последняя наблюдаемая цена в TON × текущее общее предложение × курс TON/USD из снимка. Это не капитализация свободного обращения. Динамика за сутки рассчитывается только при наличии исходной цены и полного периода наблюдения. Графики показывают последнюю наблюдаемую цену по часам; если снимок старше двух часов или последняя сделка старше суток, динамика скрывается, а последняя доступная цена и оценка помечаются как устаревшие. Новые адреса и снимки можно вносить в сборку каталога.</p></details>''',s,count=1,flags=re.S)
s=s.replace('<p id="dialogText"></p>','<p id="dialogText"></p><div id="dialogLinks" class="buttons"></div>')
css='''
.catalogHead{flex-wrap:wrap}.catalogHead>div{flex:1 1 190px}.search{flex:0 1 290px}#filter{font:inherit;font-size:14px;background:#142139;color:#edf3ff;border:1px solid #405775;border-radius:10px;padding:10px;max-width:100%}.row.pending{appearance:none;color:inherit;background:none;border:0;border-bottom:1px solid #26364c75;text-align:left;width:100%;font-family:inherit}.row.pending:hover{background:#1c3051}.row .domain-live{color:#80caff}.row .domain-pending{color:#b3b9c7}.token strong,.token small{overflow-wrap:anywhere}.coin img{object-fit:contain}.coin{animation:token-wave 4s ease-in-out infinite;transform-origin:15% 50%}@keyframes token-wave{0%,100%{transform:rotate(-3deg) skewY(-1deg)}50%{transform:rotate(3deg) skewY(1deg)}}@media(prefers-reduced-motion:reduce){.coin{animation:none}}.cardline>a{font-weight:650;color:#edf3ff}.summary{gap:12px 22px}.chart-cell{min-width:0}.row{min-height:70px}.row>span{min-width:0}.mobileprice{overflow-wrap:anywhere}#dialogLinks{margin-bottom:10px}#filter:focus-visible{outline:2px solid var(--blue)}
@media(max-width:700px){.catalogHead>div,.search{flex:auto;width:100%}#filter{width:100%}.row{grid-template-columns:minmax(68px,1fr) minmax(52px,65px) 36px 56px;gap:5px;padding:10px 7px}.token{gap:5px}.token strong{font-size:12px}.token small{font-size:10px}.coin{width:23px;height:23px}.row.tablehead{line-height:1.2}.row .change{font-size:12px}.row>span:nth-child(2){font-size:12px}.row .mobileprice{font-size:10px}}
@media(max-width:350px){.wrap{padding:0 10px}.row{grid-template-columns:minmax(60px,1fr) 58px 28px 52px;gap:3px}.token .coin{width:20px;height:20px}.row .token small{max-width:100%}.row .change{font-size:11px}.brand strong{font-size:20px}.demo{display:none}}
'''
s=s.replace('</style>',css+'.stale-label{display:block;color:#ffd18a;font-size:10px;line-height:1.3;margin-top:3px}'+ '</style>',1)
payload=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<','\\u003c')
s=re.sub(r'<script>.*?</script>',lambda _: '<script type="application/json" id="catalog-data">'+payload+'</script><script>'+ (ROOT/'app.js').read_text()+'</script>',s,count=1,flags=re.S)
(ROOT/'index.html').write_text(s)
print('Built',len(data['tokens']),'projects;',len(s.encode()),'bytes')
