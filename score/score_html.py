import json
R = json.load(open("result.json", encoding="utf-8"))
tpl = r'''<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>米国株 暴落リスク監視（検証付き）</title>
<style>
:root{--fg:#1a1a1a;--bg:#f7f7f5;--card:#fff;--line:#ddd;--r:#c0392b;--y:#d4a017;--b:#2e7d9a;--mut:#666}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font-family:"Yu Gothic UI","Meiryo",sans-serif;line-height:1.7}
.w{max-width:980px;margin:0 auto;padding:20px 16px 60px}
h1{font-size:22px;margin:0 0 4px}h2{font-size:18px;margin:32px 0 10px;border-left:5px solid var(--fg);padding-left:10px}
.sub{color:var(--mut);font-size:13px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;margin:12px 0}
.gauge{display:flex;gap:20px;align-items:center;flex-wrap:wrap}
.big{font-size:56px;font-weight:700;line-height:1}
.lab{font-size:20px;font-weight:700}
.bar{height:16px;border-radius:8px;background:linear-gradient(90deg,var(--b),var(--y) 50%,var(--r));position:relative;width:320px;max-width:100%}
.bar i{position:absolute;top:-5px;width:4px;height:26px;background:#000;border-radius:2px}
table{border-collapse:collapse;width:100%;font-size:14px}th,td{border-bottom:1px solid var(--line);padding:7px 8px;text-align:left;vertical-align:top}
th{background:#f0f0ec}
.dot{display:inline-block;width:14px;height:14px;border-radius:50%;vertical-align:-2px;margin-right:6px}
.s0{background:var(--b)}.s1{background:var(--y)}.s2{background:var(--r)}
.warn{background:#fff6e0;border:1px solid #e8c766;border-radius:10px;padding:12px 14px;font-size:14px}
.bad{color:var(--r);font-weight:700}.good{color:#2e7d32;font-weight:700}
canvas{width:100%;height:320px;display:block}
.small{font-size:13px;color:var(--mut)}
</style></head><body><div class="w">
<h1>米国株 暴落リスク監視（検証付き）</h1>
<div class="sub" id="asof"></div>
<div class="warn" style="margin-top:12px"><b>先に注意：</b>これは「暴落の日を当てる」ツールではありません。複数の公開指標から、いまが<b>危険度の高い局面かどうか</b>を示す試作版です。投資判断の補助にとどめ、売買の指示としては使わないでください。下の「過去の検証」では、見逃した暴落も正直に表示しています。</div>

<h2>いまの警戒度</h2>
<div class="card"><div class="gauge">
<div><div class="big" id="score"></div><div class="sub">0〜100（赤=2点・黄=1点・青=0点を合計して換算）</div></div>
<div><div class="lab" id="lab"></div><div class="bar"><i id="mk"></i></div><div class="sub" id="spx"></div></div>
</div><p id="reading" style="margin:12px 0 0"></p></div>

<h2>8つの指標の現在の信号</h2>
<div class="card"><table id="cur"><tr><th>指標</th><th>現在値</th><th>信号</th><th>赤・黄の基準</th></tr></table></div>

<h2>警戒度とS&amp;P500の推移（1998年〜）</h2>
<div class="card"><canvas id="ch"></canvas><div class="small">黒線＝S&amp;P500（対数目盛）／赤い面＝警戒度が45以上だった期間</div></div>

<h2>過去の検証①：警戒度が高いと、その後1年に大きく下がったか</h2>
<div class="card"><div class="small" style="margin-bottom:6px">各日の警戒度ごとに、その後252営業日（約1年）以内の最大下落率を集計（期間は <span id="per"></span>、<span id="nn"></span>日分）。</div>
<table id="tab"><tr><th>警戒度</th><th>該当日の割合</th><th>1年以内に-10%以上下落</th><th>1年以内に-20%以上下落</th><th>下落率の中央値</th></tr></table>
<p id="tabread"></p></div>

<h2>過去の検証②：大きな下落（-20%以上）を事前に捉えられたか</h2>
<div class="card"><table id="ev"><tr><th>下落局面（高値→安値）</th><th>下落率</th><th>高値時の警戒度</th><th>高値前6か月の最大</th><th>警戒度45以上になった日（高値の何日前）</th></tr></table>
<p id="evread"></p></div>

<h2>過去の検証③：誤警報（警戒度45以上が2週間以上続いた期間）</h2>
<div class="card"><table id="runs"><tr><th>期間</th><th>日数</th><th>最大</th><th>開始後1年の最大下落</th><th>-20%に到達</th></tr></table><p id="runread"></p></div>

<h2>このツールの限界</h2>
<div class="card"><ul style="margin:0;padding-left:20px;font-size:14px">
<li><b>突発型の暴落は事前に捉えにくい</b>：2020年のコロナ急落や2022年の下落は、高値の時点で警戒度がほぼ平常でした（上の表②）。</li>
<li><b>基準値は筆者の仮置き</b>：赤・黄の境目や重み（全指標を同じ重み）は調整していません。過去データに合わせすぎないよう、あえて単純にしています。</li>
<li><b>検証は同じデータで作った基準を同じ期間で見ています</b>：本当の予測力を示すものではありません。参考値です。</li>
<li><b>データの公表遅れ</b>：金利差は1日、失業関連は5〜7日遅れて反映する簡易補正を入れていますが、後から修正された値が混ざる可能性があります（金融環境指数など）。</li>
<li><b>動画の「6つの先行指標」</b>は中身が非公開のため再現していません。近い性質の公開指標で代用しています。</li>
<li><b>入れていないもの</b>：株価の割高度（シラーPER等）、新高値・新安値の数、業績指標。信用取引残高は月次で、公表の約3週間後に反映しています。次の改良候補です。</li>
<li>データ出所：FRED（セントルイス連銀）、Yahoo Finance。</li></ul></div>
</div>
<script>
const R=__DATA__;
const $=id=>document.getElementById(id);
$("asof").textContent="データ日付: "+R.asof+"（S&P500の最終日）／ 作成: "+R.built+"";
$("score").textContent=R.score;
const lv=R.score>=45?["高：警戒","var(--r)"]:R.score>=25?["中：注意","var(--y)"]:["低：平常","var(--b)"];
$("lab").textContent="警戒度 "+lv[0];$("lab").style.color=lv[1];
$("mk").style.left=Math.min(98,R.score)+"%";
$("spx").textContent="S&P500 "+R.spx.toLocaleString()+"（直近高値から "+R.ddhigh+"%）";
const t=R.tab;
$("reading").innerHTML="過去の同じ警戒度の日（"+lv[0].slice(0,1)+"区分）では、その後1年以内に-20%以上下がった割合は <b>"+(R.score>=45?t[2].p20:R.score>=25?t[1].p20:t[0].p20)+"%</b>（全期間の平均は "+R.base.p20+"%）でした。<b>ただしこれは確率であり、下がると決まったわけではありません。</b>";
const nm=["青（平常）","黄（注意）","赤（警戒）"];
const crit={curve:"黄:0.5以下／赤:0以下（逆イールド）",sahm:"黄:0.3以上／赤:0.5以上",claims:"黄:1.15倍以上／赤:1.30倍以上",credit:"黄:0.5pt以上／赤:1.0pt以上",nfci:"黄:-0.3以上／赤:-0.1以上",vix:"黄:22以上／赤:30以上",margin:"黄:前年比+30%以上／赤:+50%以上（過熱）",trend:"黄:50日線が200日線の下／赤:株価が200日線の下"};
const fm=(k,v)=>k=="trend"?(v*100).toFixed(1)+"%（200日線比）":k=="margin"?v.toFixed(1)+"%（前年比）":v;
R.cur.forEach(c=>{const tr=document.createElement("tr");tr.innerHTML="<td>"+c.name+"</td><td>"+fm(c.k,c.val)+"</td><td><span class='dot s"+c.sig+"'></span>"+nm[c.sig]+"</td><td class='small'>"+crit[c.k]+"</td>";$("cur").appendChild(tr)});
$("per").textContent=R.start+"〜";$("nn").textContent=R.n.toLocaleString();
["低(0-24)","中(25-44)","高(45以上)"].forEach((b,i)=>{const x=t[i];const tr=document.createElement("tr");tr.innerHTML="<td>"+x.b+"</td><td>"+x.share+"%</td><td>"+x.p10+"%</td><td><b>"+x.p20+"%</b></td><td>"+x.med+"%</td>";$("tab").appendChild(tr)});
const tr0=document.createElement("tr");tr0.innerHTML="<td>全体（基準）</td><td>100%</td><td>"+R.base.p10+"%</td><td>"+R.base.p20+"%</td><td>"+R.base.med+"%</td>";tr0.style.background="#f6f6f2";$("tab").appendChild(tr0);
$("tabread").innerHTML="警戒度が高い日は、低い日に比べて1年以内に-20%以上下がる割合が <b>"+(t[2].p20/t[0].p20).toFixed(1)+"倍</b> でした（"+t[0].p20+"% → "+t[2].p20+"%）。一方、高い日でも約"+(100-t[2].p20).toFixed(0)+"%は-20%に届いていません。<b>外れも多い</b>ことが分かります。";
let caught=0;
R.events.forEach(e=>{const ok=e.lead!==null&&e.lead>=0;if(e.lead!==null)caught++;const tr=document.createElement("tr");tr.innerHTML="<td>"+e.peak+" → "+e.trough+"</td><td>"+e.dd+"%</td><td>"+e.score_peak+"</td><td>"+e.max6m+"</td><td>"+(e.lead===null?"<span class='bad'>45に達せず（事前に捉えられず）</span>":"<span class='good'>"+e.lead+"日前</span>")+"</td>";$("ev").appendChild(tr)});
$("evread").innerHTML=R.events.length+"回の大きな下落のうち、高値の前に警戒度45以上になっていたのは <b>"+caught+"回</b>。ただし2000年・2007年は、警戒度が上がったのが高値のわずか"+R.events.filter(e=>e.lead!==null).map(e=>e.lead+"日").join("・")+"前で、<b>余裕のある早期警報ではありません</b>。急落型（2020・2022年）は見逃しています。";
let hit=0,tot=0;
R.runs.forEach(r=>{tot++;if(r.hit)hit++;const tr=document.createElement("tr");tr.innerHTML="<td>"+r.a+" 〜 "+r.b+"</td><td>"+r.days+"</td><td>"+r.mx+"</td><td>"+(r.fwd===null?"-":r.fwd+"%")+"</td><td>"+(r.hit===null?"-":r.hit?"<span class='good'>はい</span>":"<span class='bad'>いいえ（誤警報）</span>")+"</td>";$("runs").appendChild(tr)});
$("runread").innerHTML="高警戒の期間 "+tot+" 回のうち、その後1年で-20%に到達したのは <b>"+hit+" 回</b>。残りは、-10%前後の下落や、ほとんど下がらなかった誤警報です。<b>また、当たった回のうち2000〜2001年・2020年は、すでに下落が始まった後に点灯したもの</b>で、予知というより「いま危険な局面にいる」という確認に近い動きでした。";
// chart
const cv=$("ch"),dpr=window.devicePixelRatio||1;
function draw(){const W=cv.clientWidth,H=cv.clientHeight;cv.width=W*dpr;cv.height=H*dpr;const g=cv.getContext("2d");g.scale(dpr,dpr);g.clearRect(0,0,W,H);
const c=R.chart,n=c.d.length,L=40,Rr=10,T=10,B=24;const lo=Math.log(Math.min(...c.spx)),hi=Math.log(Math.max(...c.spx));
const X=i=>L+(W-L-Rr)*i/(n-1),Y=v=>T+(H-T-B)*(1-(Math.log(v)-lo)/(hi-lo));
g.fillStyle="rgba(192,57,43,.22)";for(let i=0;i<n;i++){if(c.sc[i]>=45){g.fillRect(X(i)-1,T,(W-L-Rr)/n+2,H-T-B)}}
g.strokeStyle="#1a1a1a";g.lineWidth=1.4;g.beginPath();c.spx.forEach((v,i)=>i?g.lineTo(X(i),Y(v)):g.moveTo(X(i),Y(v)));g.stroke();
g.fillStyle="#666";g.font="11px sans-serif";let ly=0;c.d.forEach((d,i)=>{const y=+d.slice(0,4);if(y%5==0&&y!=ly&&d.slice(5,7)<="01"){ly=y;g.fillText(y,X(i)-10,H-6)}});
[1000,2000,4000,7000].forEach(v=>{if(Math.log(v)>lo&&Math.log(v)<hi){g.fillText(v,2,Y(v)+4);g.strokeStyle="#eee";g.lineWidth=1;g.beginPath();g.moveTo(L,Y(v));g.lineTo(W-Rr,Y(v));g.stroke()}});}
draw();window.addEventListener("resize",draw);
</script></body></html>'''
open("score.html", "w", encoding="utf-8").write(tpl.replace("__DATA__", json.dumps(R, ensure_ascii=False)))
print("ok")
