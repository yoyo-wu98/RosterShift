"""Standalone research reader and print layout generated from the same Markdown and scored cases."""
from pathlib import Path
from html import escape
import base64,json,re
import markdown
from lab.external import questions
from lab.forks import ROOT,read
from society import parse
base=ROOT.parent
parts=re.split(r'\n(?=## [1-9]　)',(base/'论文.md').read_text())
assert len(parts)==10
def embed(match):
    src=base/match[1]
    encoded=base64.b64encode(src.read_bytes()).decode('ascii')
    return 'src="data:image/png;base64,'+encoded+'"'
def chapter(text,index):
    html=markdown.markdown(text,extensions=['tables'])
    html=re.sub('src="(figures/[^"]+)"',embed,html)
    html=re.sub(r'href="(?!https?:)([^"]+)"',r'href="https://github.com/yoyo-wu98/RosterShift/blob/v4.0/\1"',html)
    return f'<section id="s{index}"><header><strong>RosterShift</strong><span>4.0　/　工作论文</span></header>'+html+f'<footer><span>Agent 社会制度实验　·　2026.12.12</span><span>{index+1} / 10</span></footer></section>'
cases={r['i']:r for r in read(ROOT/'external.json')}
rows=[]
for i,j,q,gold in questions():
    raw=read(ROOT/'records/external'/f'{i}-extract-0-0.json')
    fields=parse(raw['text'])
    rows.append(dict(i=i,story=j,q=q,gold=gold,raw=fields,pred=cases[i]['predictions'],changed=cases[i]['changed']))
payload=json.dumps(rows,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
html='''<!doctype html><html lang="zh-CN"><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>失责之后，Agent 应该失去哪项权利？ · RosterShift 4.0</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f0f0e9;color:#193432;font:16px/1.8 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif}main{max-width:942px;margin:24px auto}section,aside,nav{margin-bottom:16px;background:#fffffc;padding:40px 52px;border:1px solid #d7ded4}h1,h2{font-family:"Songti SC",serif;font-weight:700;line-height:1.28;letter-spacing:-.02em;margin:.35em 0 .65em}h1{font-size:36px}h2{font-size:28px}p{margin:0 0 15px}a{color:#086254;text-underline-offset:3px}header,footer{display:flex;justify-content:space-between;align-items:center;color:#3f665d;font-size:13px}header{border-bottom:2px solid #15765f;margin-bottom:24px;padding-bottom:8px}footer{border-top:1px solid #b3c5bb;margin-top:30px;padding-top:8px}table{border-collapse:collapse;width:100%;font-size:14px;line-height:1.55;margin:18px 0 23px;font-variant-numeric:tabular-nums}th,td{padding:9px 8px;border-bottom:1px solid #c8d6cf}th{background:#145647;color:white;font-weight:500;text-align:left}tbody tr:nth-child(even){background:#edf4ef}img{width:96%;display:block;margin:0 auto}nav{padding:18px 30px}nav a{margin:3px 20px 3px 0;display:inline-block}select,button{font:inherit;color:#124f44;background:#f4f8f5;border:1px solid #98b4a9;border-radius:4px;padding:5px 12px;max-width:100%}button{cursor:pointer}aside p{font-size:15px}.bar{display:flex;gap:10px;flex-wrap:wrap;align-items:center}.case{background:#f1f5f0;padding:16px 20px;margin:20px 0}pre{font:14px/1.65 "SF Mono",monospace;max-width:100%;overflow-wrap:anywhere;white-space:pre-wrap}summary{cursor:pointer;color:#075547}button:disabled{opacity:.4}#count{font-size:14px}
@media(max-width:690px){main{margin:0}section,aside,nav{padding:19px 16px}#allocator table{white-space:nowrap}table{display:block;overflow-x:auto;font-size:13px}h1{font-size:28px}h2{font-size:23px}}
@page{size:A4;margin:0}
@media print{body{background:white;font-size:11.55pt;line-height:1.68;-webkit-print-color-adjust:exact;print-color-adjust:exact}main{margin:0;max-width:none}section{margin:0;min-height:296mm;position:relative;padding:15mm 18mm 19mm;border:none;break-after:page;background:white}section:last-of-type{break-after:auto}nav,aside{display:none}header,footer{font-size:9pt}header{margin-bottom:6mm}footer{position:absolute;bottom:10mm;left:18mm;right:18mm;margin:0}h1{font-size:24pt}h2{font-size:20pt}p{margin:0 0 3.6mm}table{font-size:9.9pt;margin:3.5mm 0 4.2mm;line-height:1.45}td,th{padding:1.7mm 2mm}img{width:auto;max-width:100%;max-height:55mm}a{text-decoration:none}section#s9{font-size:11pt}section#s4,section#s5{font-size:11.2pt}}
</style><main><nav><a href="#cases">逐题核对 560 个答案</a><a href="#s4">改签名额</a><a href="#allocator">模拟名额结转</a><a href="#s7">独立复验</a><a href="https://github.com/yoyo-wu98/RosterShift/releases/tag/v4.0">下载与重放</a></nav>'''
html+=''.join(chapter(v,i) for i,v in enumerate(parts))
html+='''<aside id="allocator"><h2>同样六次改签，哪些班次会落空？</h2>
<p>选择各班需要改签的工单数。系统按顺序分配，计算每一班能处理几单。这里所有工单各占一个名额，表中只比较件数。</p>
<div class="bar" id="demand"></div><table><thead><tr><th>规则</th><th>一</th><th>二</th><th>三</th><th>四</th><th>五</th><th>六</th><th>处理总数</th></tr></thead><tbody id="routes"></tbody></table>
<p id="effect" aria-live="polite"></p><button id="reset">恢复示例</button></aside>'''
html+='''<aside id="cases"><h2>逐题核验第三方改动了什么</h2><p>这里保留七对象独立复验当时的 541/560。可以只看第三方改过方向的 66 题，或查看当时失分的 19 题。题号沿用原版数据的零起始序号。</p>
<div class="bar"><select id="filter" aria-label="筛选"><option value="edit">改过方向</option><option value="wrong">失分记录</option><option value="all">完整样本</option></select><select id="number" aria-label="原题编号"></select><button id="previous">上一题</button><button id="next">下一题</button><span id="count"></span></div>
<div class="case"><strong id="title"></strong><pre id="problem"></pre></div><table><thead><tr><th>普通解题</th><th>冲突回退</th><th>第三方裁定后</th><th>参考答案</th></tr></thead><tbody><tr id="answers"></tr></tbody></table><p id="decision"></p><details open><summary>检查模型提取的原始事实</summary><pre id="raw"></pre></details></aside></main>'''
html+='''<script>const all=PAYLOAD;const el=id=>document.getElementById(id);let view=[];function display(){const i=el('number').selectedIndex;const x=view[i];el('previous').disabled=i===0;el('next').disabled=i===view.length-1;el('count').textContent=(i+1)+' / '+view.length;el('title').textContent='故事 '+(x.story+1)+' · 原题 '+x.i;el('problem').textContent=x.q;el('raw').textContent=JSON.stringify(x.raw,null,2);el('answers').replaceChildren(...[x.pred.plain,x.pred.fallback,x.pred.custody,x.gold].map(v=>{const td=document.createElement('td');td.textContent=v||'未能映射';return td}));el('decision').textContent=x.changed?'查询对象 '+x.raw.want+' 只出现在一列，第三方把方向从 '+x.raw.reverse+' 改为 '+!x.raw.reverse+'。':'第三方保留了提交的查询方向。'}function filter(){const f=el('filter').value;view=all.filter(r=>f==='all'||(f==='edit'?r.changed:r.pred.custody!==r.gold));el('number').replaceChildren(...view.map(r=>new Option('题号 '+r.i,r.i)));el('number').selectedIndex=0;display()}el('filter').onchange=filter;el('number').onchange=display;el('previous').onclick=()=>{el('number').selectedIndex--;display()};el('next').onclick=()=>{el('number').selectedIndex++;display()};
filter();
const init=[0,2,3,2,1,1];
const controls=init.map((x,i)=>{const l=document.createElement('label'),s=document.createElement('select');l.textContent='第'+(i+1)+'班 ';for(let j=0;j<4;j++){s.append(new Option(j+' 单',j))}s.value=String(x);s.onchange=simulate;l.append(s);el('demand').append(l);return s});
function simulate(){
const demand=controls.map(s=>Number(s.value));let saved=0,left=6;
const rows=[demand.map(n=>Math.min(1,n)),demand.map(n=>{const k=Math.min(n,left);left-=k;return k}),demand.map(n=>{const k=Math.min(n,++saved);saved-=k;return k})];
const total=a=>a.reduce((x,y)=>x+y,0);
el('routes').replaceChildren(...rows.map((values,i)=>{const row=document.createElement('tr');for(const t of [['当班清零','预付六次','余额结转'][i],...values,total(values)]){const cell=document.createElement('td');cell.textContent=t;row.append(cell)}return row}));
el('effect').textContent='共需改签 '+total(demand)+' 单。和当班清零相比，余额结转多处理 '+(total(rows[2])-total(rows[0]))+' 单。后三班预付可处理 '+total(rows[1].slice(3))+' 单，结转可处理 '+total(rows[2].slice(3))+' 单。'}
el('reset').onclick=()=>{controls.forEach((s,i)=>s.value=String(init[i]));simulate()};
simulate()</script></html>'''.replace('PAYLOAD',payload)
(base/'results.html').write_text(html)
