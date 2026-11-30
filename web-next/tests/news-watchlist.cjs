const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs'), ts=require('typescript');
require.extensions['.ts']=(m,p)=>m._compile(ts.transpileModule(fs.readFileSync(p,'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS}}).outputText,p);

test('default watchlist and symbol rows retain server ranking; all includes unrelated articles',()=>{
  const {filterHeadlines}=require('../lib/news-watchlist.ts');
  const rows=[{id:'a',symbols:[]},{id:'b',symbols:['US100.pro']},{id:'c',symbols:['OILWTI.pro']}];
  assert.deepEqual(filterHeadlines(rows,'watchlist').map(x=>x.id),['b','c']);
  assert.deepEqual(filterHeadlines(rows,'US100.pro').map(x=>x.id),['b']);
  assert.deepEqual(filterHeadlines(rows,'all'),rows);
});
