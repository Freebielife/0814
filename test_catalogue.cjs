const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
(async()=>{
 const browser=await chromium.launch({...(process.env.CHROME_BIN?{executablePath:process.env.CHROME_BIN}:{}),headless:true,args:['--no-sandbox']});
 try{
  for(const width of [320,360,390,768,1440]){
   const page=await browser.newPage({viewport:{width,height:900}});
   const errors=[];page.on('pageerror',e=>errors.push(String(e)));
   await page.route(/^https?:/,route=>route.abort());
   await page.goto(pathToFileURL(path.resolve('index.html')).href);
   const result=await page.evaluate(()=>{
    const now=Date.now()/1000, token={repo:'T',symbol:'T',name:'Token',price:.013,supply:100,asOf:now-60,lastTrade:now-60,change:0,partial:false,series:[.013,.013]};
    const cases=[token,{...token,asOf:now-3601},{...token,asOf:now-7201},{...token,asOf:now-21601},{...token,lastTrade:now-90000,noTrades24h:true},{...token,change:3,changeCached:true},{repo:'N',symbol:'N',name:'None'}];
    const labels=cases.map(t=>({delta:changeDisplay(t),age:ageLabel(t),row:row(t).textContent}));
    const archived={...token,repo:'UTON',symbol:'uTON',master:'EQAfF5j3JMIpZlLmACv7Ub7RH7WmiVMuV4ivcgNYHvNnqHTz',archived:true,change:999,archive:{tvl:{usd:29227,asOf:'2026-11-28'}}};
    tokens=[...cases.map((t,i)=>({...t,repo:'case'+i,symbol:'C'+i})),archived];summary();
    const archiveState={buy:!!document.querySelector('.archive-row .trade-buy'),rank:[...document.querySelectorAll('#up,#down,#hot')].some(n=>n.textContent.includes('uTON')),text:document.querySelector('.archive-row').textContent,cap:capTON(archived),movement:movement(archived)};
    const overflow=[];for(const language of languages){lang=language;applyLanguage();overflow.push(document.documentElement.scrollWidth-document.documentElement.clientWidth)}
    return {labels,overflow,archiveState};
   });
   assert.equal(result.labels[0].age,null);assert.equal(result.labels[0].delta.text,'0,00%');
   assert.deepEqual(result.labels.slice(1,4).map(x=>x.age),[{hours:1,level:'age-yellow'},{hours:2,level:'age-orange'},{hours:6,level:'age-red'}]);
   assert.equal(result.labels[4].delta.text,'Без торгов');assert.equal(result.labels[5].delta.cached,true);assert.equal(result.labels[6].delta.text,'Ожидаем данные');
   assert.equal(result.archiveState.buy,false);assert.equal(result.archiveState.rank,false);assert.equal(result.archiveState.cap,null);assert.equal(result.archiveState.movement,false);assert.match(result.archiveState.text,/Рестейкинг прекращён/);assert.match(result.archiveState.text,/TVL/);
   assert.ok(result.labels.every(x=>!x.row.includes('—')));assert.deepEqual(result.overflow,[0,0,0,0]);assert.deepEqual(errors,[]);
   console.log('Viewport',width,'four languages and all market states passed');await page.close();
  }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
