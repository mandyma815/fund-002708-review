# -*- coding: utf-8 -*-
"""构建脚本：模板 + 数据 → index.html"""
import io, sys, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
t = open("index.template.html", encoding="utf-8").read()

# 1) HTML: 04节插入散点图卡片（矩阵之前）
old = '''  <h3 data-i18n="to_h" style="font-size:15px;margin:18px 0 4px">前十大换手矩阵（最近十个季度）</h3>'''
new = '''  <h3 data-i18n="sc_h" style="font-size:15px;margin:18px 0 4px">前十大权重轨迹（最近十个季度）</h3>
  <p class="lede" data-i18n="sc_lede">x轴=季度，y轴=该股当季占净值比；每个点=一只股票当季的前十大权重，连线=权重的升降路径；同一股票同一颜色（与下方换手矩阵一致，8色循环）。悬停任意点高亮该股全部轨迹，悬停矩阵行同样联动。</p>
  <div class="card"><div id="scatterCard"></div></div>
  <h3 data-i18n="to_h" style="font-size:15px;margin:18px 0 4px">前十大换手矩阵（最近十个季度）</h3>'''
assert old in t; t = t.replace(old, new)

# 2) JS: 重写 04b 块（共享颜色映射 + 矩阵 + 散点图 + 联动高亮）
m0 = t.find("/* ---------- 04b top-10 turnover matrix (last 10 quarters) ---------- */")
m1 = t.find("/* ---------- 04 quarter explorer ---------- */")
assert m0 > 0 and m1 > m0
new_block = '''/* ---------- 04b top-10 turnover: weight-trajectory scatter + matrix ---------- */
function textColorFor(hex){
 const r=parseInt(hex.slice(1,3),16)/255,g=parseInt(hex.slice(3,5),16)/255,b=parseInt(hex.slice(5,7),16)/255;
 return (0.2126*r+0.7152*g+0.0722*b) > 0.45 ? "#0b0b0b" : "#ffffff";
}
function getTurnoverData(){
 const qs=D.quarters.slice(-10);
 const colIdx={}; qs.forEach((q,i)=>colIdx[q]=i);
 const seen={}, rows=[];
 qs.forEach(q=>{ D.holdings[q].forEach(h=>{
   const nm=h[1];
   if(!seen[nm]){ seen[nm]={name:nm,ind:h[3],first:colIdx[q],maxW:h[2],w:{}}; rows.push(seen[nm]); }
   seen[nm].w[q]=h[2]; if(h[2]>seen[nm].maxW) seen[nm].maxW=h[2];
 });});
 rows.sort((a,b)=> a.first-b.first || b.maxW-a.maxW);
 const colorOf={}; rows.forEach((r,i)=>{ colorOf[r.name]=IND_SERIES[i%8][1]; });
 return {qs:qs,rows:rows,colorOf:colorOf};
}
function hlStock(name){
 document.querySelectorAll("#scatterCard [data-stock]").forEach(el=>{
   el.style.opacity = (!name || el.getAttribute("data-stock")===name) ? "" : "0.08";
 });
}
function renderScatter(){
 const el=document.getElementById("scatterCard"); el.textContent="";
 const TD=getTurnoverData(); const qs=TD.qs;
 const W=Math.min(el.clientWidth||900,1060), H=330, padL=46,padR=10,padT=14,padB=26, ymax=11;
 const svgNS="http://www.w3.org/2000/svg"; const svg=document.createElementNS(svgNS,"svg");
 svg.setAttribute("viewBox","0 0 "+W+" "+H); svg.setAttribute("height",H);
 const xq = function(qi){ return padL+(W-padL-padR)*(qi+0.5)/qs.length; };
 const yw = function(w){ return padT+(H-padT-padB)*(1-w/ymax); };
 for(var v=0;v<=10;v+=2){ var yy=yw(v);
   var g=document.createElementNS(svgNS,"line"); g.setAttribute("x1",padL);g.setAttribute("x2",W-padR);
   g.setAttribute("y1",yy);g.setAttribute("y2",yy); g.setAttribute("stroke","var(--grid)");
   svg.appendChild(g);
   var tx=document.createElementNS(svgNS,"text"); tx.setAttribute("x",padL-6);tx.setAttribute("y",yy+4);
   tx.setAttribute("text-anchor","end");tx.setAttribute("font-size","10.5");tx.setAttribute("fill","var(--ink-3)");
   tx.textContent=v+"%"; svg.appendChild(tx); }
 qs.forEach(function(q,qi){ var xx=xq(qi);
   var g=document.createElementNS(svgNS,"line"); g.setAttribute("x1",xx);g.setAttribute("x2",xx);
   g.setAttribute("y1",padT);g.setAttribute("y2",H-padB); g.setAttribute("stroke","var(--grid)");
   svg.appendChild(g);
   var tx=document.createElementNS(svgNS,"text"); tx.setAttribute("x",xx);tx.setAttribute("y",H-8);
   tx.setAttribute("text-anchor","middle");tx.setAttribute("font-size","10.5");tx.setAttribute("fill","var(--ink-3)");
   tx.textContent=q.slice(2).replace("20","'"); svg.appendChild(tx); });
 TD.rows.forEach(function(r){
   var hex=cssVar(TD.colorOf[r.name]);
   var nm=(LANG==="en"&&D.nameEN[r.name])?D.nameEN[r.name]:r.name;
   var run=[];
   var flush=function(){
     if(run.length>1){
       var d=run.map(function(p,i){ return (i?"L":"M")+xq(p[0]).toFixed(1)+" "+yw(p[1]).toFixed(1); }).join("");
       var pl=document.createElementNS(svgNS,"path"); pl.setAttribute("d",d);
       pl.setAttribute("fill","none"); pl.setAttribute("stroke",hex);
       pl.setAttribute("stroke-width","1.5"); pl.setAttribute("opacity","0.38");
       pl.setAttribute("data-stock",r.name);
       svg.appendChild(pl);
     }
     run=[];
   };
   qs.forEach(function(q,qi){
     var w=r.w[q];
     if(w===undefined){ flush(); return; }
     run.push([qi,w]);
     var c=document.createElementNS(svgNS,"circle");
     c.setAttribute("cx",xq(qi)); c.setAttribute("cy",yw(w)); c.setAttribute("r","4.5");
     c.setAttribute("fill",hex); c.setAttribute("stroke","var(--surface-1)"); c.setAttribute("stroke-width","1.5");
     c.setAttribute("data-stock",r.name); c.style.cursor="pointer";
     c.addEventListener("pointerenter",function(){ hlStock(r.name);
       ttShow(q,[[nm,w+"% "+indName(r.ind),hex]]); });
     c.addEventListener("pointerleave",function(){ hlStock(null); ttHide(); });
     svg.appendChild(c);
   });
   flush();
 });
 el.appendChild(svg);
}
function renderTurnover(){
 const el=document.getElementById("turnoverCard"); el.textContent="";
 const TD=getTurnoverData(); const qs=TD.qs;
 const tb=document.createElement("table"); tb.className="vt tmx";
 const thead=document.createElement("thead"); const hr=document.createElement("tr");
 const th0=document.createElement("th"); th0.textContent=T("name"); hr.appendChild(th0);
 qs.forEach(q=>{ const th=document.createElement("th"); th.textContent=q.slice(2).replace("20","'"); hr.appendChild(th); });
 thead.appendChild(hr); tb.appendChild(thead);
 const tbod=document.createElement("tbody");
 TD.rows.forEach(r=>{
   const tr=document.createElement("tr");
   const td0=document.createElement("td"); td0.className="rn";
   td0.textContent=(LANG==="en"&&D.nameEN[r.name]) ? D.nameEN[r.name] : r.name;
   tr.appendChild(td0);
   tr.addEventListener("pointerenter",()=>hlStock(r.name));
   tr.addEventListener("pointerleave",()=>hlStock(null));
   qs.forEach(q=>{
     const td=document.createElement("td"); const w=r.w[q];
     if(w===undefined){ td.className="dot"; td.textContent="·"; }
     else{
       const hex=cssVar(TD.colorOf[r.name]); td.className="cell";
       td.style.background=hex; td.style.color=textColorFor(hex);
       td.textContent=w;
       td.addEventListener("pointerenter",()=>{ hlStock(r.name);
         ttShow(q,[ [td0.textContent, w+"% "+indName(r.ind), hex] ]); });
       td.addEventListener("pointerleave",()=>{ hlStock(null); ttHide(); });
     }
     tr.appendChild(td);
   });
   tbod.appendChild(tr);
 });
 tb.appendChild(tbod); el.appendChild(tb);
}

/* ---------- 04 quarter explorer ---------- */'''
t = t[:m0] + new_block + t[m1:]

# 3) 挂接 renderScatter：applyLang / theme / resize
old = " renderTiles(); renderNav(); renderYear(); renderInd(); renderExplorer(); renderFlows(); renderTurnover();"
new = " renderTiles(); renderNav(); renderYear(); renderInd(); renderExplorer(); renderFlows(); renderTurnover(); renderScatter();"
assert old in t; t = t.replace(old, new)
old = " renderNav(); renderInd(); renderTiles(); renderTurnover();\n});"
new = " renderNav(); renderInd(); renderTiles(); renderTurnover(); renderScatter();\n});"
assert old in t; t = t.replace(old, new)
old = 'window.addEventListener("resize", ()=>{ renderNav(); renderInd(); });'
new = 'window.addEventListener("resize", ()=>{ renderNav(); renderInd(); renderScatter(); });'
assert old in t; t = t.replace(old, new)

# 4) i18n 新键（zh/en）
old = 'to_h:"前十大换手矩阵（最近十个季度）"'
new = 'sc_h:"前十大权重轨迹（最近十个季度）",sc_lede:"x轴=季度，y轴=该股当季占净值比；每个点=一只股票当季的前十大权重，连线=权重的升降路径；同一股票同一颜色（与下方换手矩阵一致，8色循环）。悬停任意点高亮该股全部轨迹，悬停矩阵行同样联动。",to_h:"前十大换手矩阵（最近十个季度）"'
assert old in t; t = t.replace(old, new)
old = 'to_h:"Top-10 turnover matrix (last ten quarters)"'
new = 'sc_h:"Top-10 weight trajectories (last ten quarters)",sc_lede:"X = quarter, Y = weight of NAV that quarter; each dot = one stock top-10 weight, the connecting line = its rise/fall path. The same stock keeps the same color (matching the matrix below; 8-color cycle). Hover any dot to spotlight that stock full trajectory; hovering a matrix row does the same.",to_h:"Top-10 turnover matrix (last ten quarters)"'
assert old in t; t = t.replace(old, new)

open("index.template.html", "w", encoding="utf-8").write(t)
D = json.load(open("../msim-002708/page_data.json", encoding="utf-8"))
D["yearly"][5]["bench"] = -11.8
D["nameEN"] = json.load(open("../msim-002708/nameEN.json", encoding="utf-8"))
open("index.html", "w", encoding="utf-8").write(t.replace("__DATA__", json.dumps(D, ensure_ascii=False, separators=(",", ":"))))
print("rebuilt", len(t)//1024, "KB, scatter OK")
