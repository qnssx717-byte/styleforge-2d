const $=s=>document.querySelector(s);let profile={},file=null,last=null,analysis=null,saved=JSON.parse(localStorage.getItem("sf2d_profiles")||"[]");
const keys=[["linework","线条表现"],["character_design","人物造型"],["color_system","色彩体系"],["lighting","光影方式"],["material_texture","材质纹理"],["background","背景表现"],["effects","特效语言"],["action","动作夸张"],["composition","镜头构图"],["detail_density","细节密度"]];
const presets={
"ink-wuxia":{style_name:"东方水墨武侠",linework:"书法式粗细变化线条，飞白与干湿笔触",character_design:"写意人物造型，重心明确，衣袂有势",color_system:"低饱和墨色与少量朱砂强调色",lighting:"留白与墨色浓淡塑造体积",material_texture:"宣纸纤维、墨晕、飞白",background:"东方山水留白与雾气层次",effects:"水墨飞散、雾气与笔触速度线",action:"武术重心明确，衣袂具有动势",composition:"主体明确，留白形成呼吸感",detail_density:"面部和兵器细节集中，背景概括",palette:["#18252A","#526D68","#C7B99A","#D9D2C2","#A64D3D"]},
"japanese-cel":{style_name:"日式清透赛璐璐",linework:"干净深褐轮廓线，局部线宽变化",character_design:"清晰剪影与简洁比例，表情克制",color_system:"低对比度清透冷暖配色",lighting:"有限阶赛璐璐阴影与柔和环境光",material_texture:"平滑色块，少量纸感颗粒",background:"柔和渐变与适度空间层次",effects:"克制的光点和轻量动态线",action:"姿态自然，动作线清楚",composition:"角色清晰，背景不抢主体",detail_density:"五官与服装重点清晰，其余简化",palette:["#E9E5DC","#A9C8C5","#748B9B","#D5A7A1","#3B414B"]},
"storybook":{style_name:"绘本水彩幻想",linework:"柔和铅笔边缘与断续手绘线",character_design:"圆润亲和的造型语言",color_system:"透明叠色与低饱和暖色",lighting:"水彩叠色与柔光",material_texture:"纸纹、水彩边缘与颜料沉积",background:"绘本式场景概括",effects:"轻柔颗粒和颜料飞溅",action:"姿态流畅且富叙事性",composition:"画面平衡，层次柔和",detail_density:"重点区域细致，保留手绘感",palette:["#E9D9C6","#A9B8A0","#D9A58B","#8B91A8","#F1E9D9"]},
"western-animation":{style_name:"欧美绘画动画",linework:"富表现力的轮廓与形体概括",character_design:"夸张剪影、节奏鲜明的造型",color_system:"高对比互补色与明确色块",lighting:"块面塑形与戏剧化明暗",material_texture:"笔刷肌理与色彩叠加",background:"具有透视和叙事细节的环境",effects:"夸张速度线与形变特效",action:"强烈动态线与动作夸张",composition:"戏剧化镜头与明确视觉引导",detail_density:"重点细节突出，层次清晰",palette:["#293241","#52796F","#E0A458","#D97757","#E8DCC8"]}};
function esc(s){return String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
function choose(id){profile={...presets[id]};$("#styleName").value=profile.style_name;$("#palette").value=profile.palette.join(", ");$("#fields").innerHTML=keys.map(([k,n])=>'<div class="field"><label>'+n+'</label><textarea rows="2" data-key="'+k+'">'+esc(profile[k])+'</textarea></div>').join("");}
function sync(){document.querySelectorAll("#fields textarea").forEach(e=>profile[e.dataset.key]=e.value);profile.style_name=$("#styleName").value;profile.palette=$("#palette").value.split(",").map(s=>s.trim()).filter(Boolean);}
function tab(id){document.querySelectorAll("nav button").forEach(b=>b.classList.toggle("active",b.dataset.tab===id));document.querySelectorAll(".panel").forEach(p=>p.classList.toggle("active",p.id===id));if(id==="library")renderSaved();}
document.querySelectorAll("nav button").forEach(b=>b.onclick=()=>tab(b.dataset.tab));$("#editPreset").onchange=e=>choose(e.target.value);choose("ink-wuxia");
$("#image").onchange=e=>{file=e.target.files[0];$("#filename").textContent=file?file.name:"未选择文件";};
function copy(text){if(navigator.clipboard?.writeText){navigator.clipboard.writeText(text).then(()=>alert("已复制。现在切换到 ChatGPT 对话，粘贴指令并附上同一张参考图。")).catch(()=>prompt("长按复制以下内容：",text));}else prompt("长按复制以下内容：",text);}
$("#analyze").onclick=async()=>{if(!file)return alert("请先上传参考图");let fd=new FormData();fd.append("image",file);fd.append("preset",$("#preset").value);$("#analyze").disabled=true;$("#analyze").textContent="正在准备分析指令…";try{let r=await fetch("/api/analyze",{method:"POST",body:fd}),d=await r.json();if(!r.ok)throw Error(d.detail);$("#analysisResult").classList.remove("muted");$("#analysisResult").innerHTML='<b>分析指令已准备好</b><p>下一步：复制指令，在当前 ChatGPT 对话中上传同一张参考图并粘贴指令。分析完成后，把我返回的 JSON 粘贴到下方导入。</p><button class="copy" id="copyAnalysis">复制 ChatGPT 分析指令</button><p class="muted">图片：'+esc(d.filename)+' · '+d.image_size.width+' × '+d.image_size.height+'</p>';$("#copyAnalysis").onclick=()=>copy(d.handoff_prompt);}catch(e){alert(e.message||"准备失败");}finally{$("#analyze").disabled=false;$("#analyze").textContent="生成 ChatGPT 分析指令 →";}};
function parseAnalysisJson(input){
 let raw=String(input||"").replace(/^\\uFEFF/,"").trim();
 raw=raw.replace(/^\x60{3}\\s*(?:json)?\\s*/i,"").replace(/\\s*\x60{3}$/,"").trim();
 raw=raw.replace(/^<escape>/i,"").replace(/<\\/escape>$/i,"").trim();
 const attempts=[raw,raw.replace(/\\\\([{}\\[\\],:])/g,"$1"),raw.replace(/\\\\([{}\\[\\],:])/g,"$1").replace(/\\\\(["'])/g,'"$1')];
 let lastError;
 for(const candidate of attempts){
   try{
     let value=JSON.parse(candidate);
     if(typeof value==="string") value=JSON.parse(value);
     if(value&&typeof value==="object"&&!Array.isArray(value)) return value;
     lastError=new Error("JSON 顶层必须是对象");
   }catch(err){lastError=err;}
 }
 throw new Error("JSON 格式无法解析。请粘贴以 { 开头、以 } 结尾的原始 JSON；系统已尝试清理多余反斜杠。详情："+(lastError?.message||"格式错误"));
}
$("#importAnalysis").onclick=()=>{try{
 analysis=parseAnalysisJson($("#analysisJson").value);
 if(!analysis.style_name)throw Error("缺少 style_name");
 if(!Array.isArray(analysis.dimensions)||analysis.dimensions.length!==10)throw Error("dimensions 必须包含完整的十个维度");
 const required=["linework","character_design","color_system","lighting","material_texture","background","effects","action","composition","detail_density"];
 const dimKeys=analysis.dimensions.map(x=>x&&x.key);
 if(required.some(k=>!dimKeys.includes(k)))throw Error("dimensions 缺少必要维度 key");
 const rules=analysis.style_rules||{};
 choose("ink-wuxia");
 profile={...profile,...analysis,...rules,style_name:analysis.style_name,palette:Array.isArray(analysis.palette)?analysis.palette:profile.palette};
 $("#styleName").value=profile.style_name;
 $("#palette").value=(profile.palette||[]).join(", ");
 document.querySelectorAll("#fields textarea").forEach(e=>{
   const value=profile[e.dataset.key];
   e.value=Array.isArray(value)?value.join("；"):String(value??"");
 });
 saveProfile(false);
 alert("分析结果已导入并保存。已兼容多余转义符和常见包装格式。可前往“编辑”调整十个维度。");
 tab("editor");
 }catch(e){alert("导入失败："+e.message);}};
$("#editPreset").onchange=e=>choose(e.target.value);
$("#save").onclick=()=>{sync();saveProfile(true);};
function saveProfile(show){sync();let item={id:Date.now(),updated:new Date().toISOString(),profile:JSON.parse(JSON.stringify(profile))};saved=[item,...saved.filter(x=>x.profile.style_name!==profile.style_name)];localStorage.setItem("sf2d_profiles",JSON.stringify(saved));if(show)alert("风格档案已保存在本机浏览器。");}
async function makePrompt(){sync();let body={profile,subject:$("#subject").value,action:$("#action").value,scene:$("#scene").value,extra:$("#extra").value};let r=await fetch("/api/prompt",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});last=await r.json();$("#promptResult").classList.remove("muted");$("#promptResult").innerHTML='<button class="copy" id="copyPrompt">复制完整提示词</button><b>正向提示词</b><div class="prompt">'+esc(last.positive)+'</div><b>反向提示词</b><div class="prompt">'+esc(last.negative)+'</div><p class="muted">复制后回到 ChatGPT，告诉我“请按这套提示词生成图像”，并附上目标图和风格参考图。</p>';$("#copyPrompt").onclick=()=>copy(last.combined);return body;}
$("#build").onclick=()=>makePrompt().then(()=>{}).catch(e=>alert(e.message));
$("#generatedFile").onchange=e=>{let f=e.target.files[0];if(!f)return;let url=URL.createObjectURL(f);$("#generated").classList.remove("muted");$("#generated").innerHTML='<img class="generated" src="'+url+'"><p>'+esc(f.name)+' · '+Math.round(f.size/1024)+' KB</p>';};
function renderSaved(){if(!saved.length){$("#savedList").textContent="还没有保存的风格档案。";return;}$("#savedList").innerHTML=saved.map((x,i)=>'<div class="saved"><b>'+esc(x.profile.style_name)+'</b><small>'+new Date(x.updated).toLocaleString()+'</small><button data-load="'+i+'">载入</button></div>').join("");document.querySelectorAll("[data-load]").forEach(b=>b.onclick=()=>{profile={...saved[+b.dataset.load].profile};$("#styleName").value=profile.style_name;$("#palette").value=(profile.palette||[]).join(", ");document.querySelectorAll("#fields textarea").forEach(e=>e.value=profile[e.dataset.key]||"");tab("editor");});}
$("#exportLibrary").onclick=()=>{let blob=new Blob([JSON.stringify(saved,null,2)],{type:"application/json"}),a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="styleforge-2d-library.json";a.click();URL.revokeObjectURL(a.href);};
$("#importFile").onchange=async e=>{let f=e.target.files[0];if(!f)return;try{let data=JSON.parse(await f.text());if(!Array.isArray(data))throw Error("备份格式应为数组");saved=[...data,...saved];localStorage.setItem("sf2d_profiles",JSON.stringify(saved));renderSaved();alert("档案备份已导入。");}catch(err){alert("导入失败："+err.message);}};
if("serviceWorker"in navigator)window.addEventListener("load",()=>navigator.serviceWorker.register("/sw.js").catch(()=>{}));
