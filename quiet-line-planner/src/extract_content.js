// Pulls the planner's content (page list, lists, prompts, bingo squares) out of ../../bujo.html
// so the print edition uses exactly the text the app ships. Run: node src/extract_content.js
const fs=require('fs'),path=require('path'),vm=require('vm');
const html=fs.readFileSync(path.join(__dirname,'..','..','bujo.html'),'utf8');
const sc=html.match(/<script[^>]*>([\s\S]*?)<\/script>/)[1];
const consts=sc.slice(sc.indexOf('const Y='),sc.indexOf('const PG='));
const fn=n=>{const i=sc.indexOf('function '+n+'(');return sc.slice(i,sc.indexOf('\n',i))};
const code=consts+'\n'+fn('hash')+'\n'+fn('rng')+'\n'+fn('shuffle')+`
function bingoCells(key,pool,m){const r=rng(hash('bingo'+key));let arr;if(pool)arr=shuffle([...pool],r).slice(0,24);else arr=shuffle([...BINGO_M[m],...shuffle([...BINGO_GEN],r).slice(0,18)],r);arr.splice(12,0,'FREE');return arr}
OUT={Y,MONTHS,WD,MT,MOODS,HOL,YT,TT,REVIEW_Q,DOODLE,BUDGET_EXP,CATS,PAGES,
 bingo:MONTHS.map((_,m)=>bingoCells('m'+m,null,m)),scbingo:bingoCells('sc',BINGO_SC,0)};`;
const ctx={OUT:null};vm.createContext(ctx);vm.runInContext(code,ctx);
fs.writeFileSync(path.join(__dirname,'content.json'),JSON.stringify(ctx.OUT,null,1));
console.log('pages',ctx.OUT.PAGES.length,'per-month',ctx.OUT.PAGES.filter(p=>p.pm).length);
