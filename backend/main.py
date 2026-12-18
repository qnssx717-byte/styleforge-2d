from __future__ import annotations
import base64, io, json, os, re
from pathlib import Path
from typing import Any
import httpx
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "frontend"
app = FastAPI(title="StyleForge 2D API", version="1.0.0")
app.mount("/assets", StaticFiles(directory=STATIC), name="assets")

DIMENSIONS = [
 ("linework","线条表现","轮廓线粗细、线条连续性、笔触方向与边缘质感"),
 ("character_design","人物造型","头身比例、轮廓剪影、五官概括、造型夸张程度"),
 ("color_system","色彩体系","主辅色、冷暖关系、饱和度、明度层级"),
 ("lighting","光影方式","阴影边缘、光源方向、明暗阶数与环境光"),
 ("material_texture","材质纹理","纸张、布料、金属、皮肤及笔刷纹理"),
 ("background","背景表现","空间层次、透视、留白、背景细节密度"),
 ("effects","特效语言","烟雾、光效、粒子、速度线与能量表现"),
 ("action","动作夸张","动态线、重心、形变、动作张力"),
 ("composition","镜头构图","景别、视角、主体占比、视觉引导"),
 ("detail_density","细节密度","细节分布、局部精度与整体简化程度")
]
PRESETS = {
 "ink-wuxia":{"name":"东方水墨武侠","linework":"书法式粗细变化线条，飞白与干湿笔触","character":"写意人物造型，重心明确，衣袂有势","palette":["#18252A","#526D68","#C7B99A","#D9D2C2","#A64D3D"],"lighting":"大面积留白与墨色浓淡塑造体积","texture":"宣纸纤维、墨晕、飞白"},
 "japanese-cel":{"name":"日式清透赛璐璐","linework":"干净深褐轮廓线，局部线宽变化","character":"清晰剪影与简洁比例，表情克制","palette":["#E9E5DC","#A9C8C5","#748B9B","#D5A7A1","#3B414B"],"lighting":"有限阶赛璐璐阴影与柔和环境光","texture":"平滑色块，少量纸感颗粒"},
 "storybook":{"name":"绘本水彩幻想","linework":"柔和铅笔边缘与断续手绘线","character":"圆润亲和的造型语言","palette":["#E9D9C6","#A9B8A0","#D9A58B","#8B91A8","#F1E9D9"],"lighting":"透明水彩叠色与柔光","texture":"纸纹、水彩边缘与颜料沉积"},
 "western-animation":{"name":"欧美绘画动画","linework":"富表现力的轮廓与形体概括","character":"夸张剪影、节奏鲜明的造型","palette":["#293241","#52796F","#E0A458","#D97757","#E8DCC8"],"lighting":"块面塑形与戏剧化明暗","texture":"笔刷肌理与色彩叠加"}
}
class StyleRequest(BaseModel):
 profile: dict[str, Any] = Field(default_factory=dict)
 subject: str = "成年角色"
 action: str = "自然站姿"
 scene: str = "简洁背景"
 extra: str = ""

def cfg():
 # Independent provider credentials: vision and image may use different vendors.
 legacy_base=os.getenv("AI_BASE_URL","").rstrip("/")
 legacy_key="".join(os.getenv("AI_API_KEY","").split())
 return {
  "vision_base":os.getenv("VISION_BASE_URL",legacy_base).rstrip("/"),
  "vision_key":"".join(os.getenv("VISION_API_KEY",legacy_key).split()),
  "vision":os.getenv("VISION_MODEL",""),
  # Image engine defaults to the already configured SiliconFlow vision credentials.
  # Explicit IMAGE_* variables can override these defaults independently.
  "image_base":os.getenv("IMAGE_BASE_URL",os.getenv("VISION_BASE_URL",legacy_base)).rstrip("/"),
  "image_key":"".join(os.getenv("IMAGE_API_KEY",os.getenv("VISION_API_KEY",legacy_key)).split()),
  "image":os.getenv("IMAGE_MODEL","Kwai-Kolors/Kolors"),
  "vision_provider":os.getenv("VISION_PROVIDER_NAME","Vision provider"),
  "image_provider":os.getenv("IMAGE_PROVIDER_NAME","Image provider")
 }
@app.get("/api/health")
async def health():
 c=cfg()
 return {"status":"ok","app":"StyleForge 2D","version":"1.1.0","ai_configured":bool(c["vision_base"] and c["vision_key"] and c["vision"] and c["image_base"] and c["image_key"] and c["image"]),"vision_configured":bool(c["vision_base"] and c["vision_key"] and c["vision"]),"image_configured":bool(c["image_base"] and c["image_key"] and c["image"]),"vision_model":c["vision"] or None,"image_model":c["image"] or None}
@app.get("/api/config")
async def config():
 c=cfg()
 return {"provider":"multi-provider","vision_provider":c["vision_provider"],"image_provider":c["image_provider"],"ai_configured":bool(c["vision_base"] and c["vision_key"] and c["vision"] and c["image_base"] and c["image_key"] and c["image"]),"vision_available":bool(c["vision_base"] and c["vision_key"] and c["vision"]),"image_available":bool(c["image_base"] and c["image_key"] and c["image"]),"dimensions":[{"key":k,"label":n,"guide":g} for k,n,g in DIMENSIONS],"presets":PRESETS}
def demo_analysis(filename,size,preset):
 p=PRESETS.get(preset,PRESETS["ink-wuxia"])
 tips=["区分外轮廓、结构线与装饰线的权重。","锁定头身比例和五官相对位置。","建立主色、辅助色、强调色三级配色。","先明确主光方向，再统一投影方向。","用高光形状、纹理尺度表现不同材质。","控制背景信息密度，保持主体轮廓清晰。","特效服从动作方向与画面节奏。","检查重心投影、关节方向和动作线连续性。","建立主体占比、视线方向与留白规则。","将精细细节集中在面部、手部和关键装备。"]
 return {"filename":filename,"image_size":{"width":size[0],"height":size[1]},"mode":"demo","style_name":p["name"],"summary":"本次为本地演示分析：已读取图片尺寸，但未启用视觉模型，因此以下是待校准的分析框架，不代表模型已识别图片内容。","dimensions":[{"key":k,"label":n,"score":0.0,"observation":"演示模式：尚未进行图像语义识别。","recommendation":tips[i]} for i,(k,n,g) in enumerate(DIMENSIONS)],"palette":p["palette"],"next_steps":["配置视觉模型后重新分析，获得基于图像证据的描述。","在编辑器中校准线条、色彩、光影与细节规则。","生成提示词并用同一参考图验证风格一致性。"]}
@app.post("/api/analyze")
async def analyze(image:UploadFile=File(...),preset:str=Form("ink-wuxia")):
 raw=await image.read()
 if len(raw)>15*1024*1024: raise HTTPException(413,"图片不能超过15MB")
 try:
  im=Image.open(io.BytesIO(raw)).convert("RGB"); size=im.size
 except Exception: raise HTTPException(400,"无法读取图片，请上传PNG/JPG/WebP")
 c=cfg()
 if not(c["vision_base"] and c["vision_key"] and c["vision"]): return demo_analysis(image.filename or "reference",size,preset)
 im.thumbnail((1400,1400)); buf=io.BytesIO(); im.save(buf,format="JPEG",quality=88)
 b64=base64.b64encode(buf.getvalue()).decode()
 prompt="请对图片进行完整2D动画风格分析。只描述可见证据，不推测不可见内容。返回JSON对象，字段style_name,summary,palette(HEX数组),dimensions(10项数组，每项含key,label,score 0-1,observation,recommendation),next_steps。十个维度："+json.dumps(DIMENSIONS,ensure_ascii=False)
 payload={"model":c["vision"],"messages":[{"role":"user","content":[{"type":"text","text":prompt},{"type":"image_url","image_url":{"url":"data:image/jpeg;base64,"+b64}}]}],"temperature":0.2}
 try:
  async with httpx.AsyncClient(timeout=120) as client:
   r=await client.post(c["vision_base"]+"/chat/completions",headers={"Authorization":"Bearer "+c["vision_key"]},json=payload); r.raise_for_status()
  content=r.json()["choices"][0]["message"]["content"]; match=re.search(r"\{.*\}",content,re.S)
  out=json.loads(match.group(0) if match else content); out.update({"filename":image.filename,"image_size":{"width":size[0],"height":size[1]},"mode":"ai"}); return out
 except Exception as e: raise HTTPException(502,"视觉模型调用失败："+str(e)[:240])
@app.post("/api/prompt")
async def prompt(req:StyleRequest):
 p=req.profile; palette=", ".join(p.get("palette",[]))
 positive=f"{p.get('style_name','2D动画风格')}；线条：{p.get('linework','清晰且有节奏的手绘线条')}；人物造型：{p.get('character_design','比例统一、剪影明确')}；光影：{p.get('lighting','统一光源与阴影逻辑')}；材质：{p.get('material_texture','材质区分清楚')}；色彩：{palette}。主体：{req.subject}；动作：{req.action}；场景：{req.scene}。保持角色身份、服装结构、肢体数量和解剖关系稳定。{req.extra}".strip()
 negative="低清晰度，模糊，结构漂移，角色身份改变，服装细节丢失，错误透视，肢体畸形，多余手指，多余肢体，断裂关节，文字水印，随机装饰"
 return {"positive":positive,"negative":negative,"combined":positive+"\n\nNegative prompt: "+negative}
@app.post("/api/generate")
async def generate(req:StyleRequest):
 c=cfg()
 if not(c["image_base"] and c["image_key"] and c["image"]):
  raise HTTPException(503,"尚未配置图像生成引擎。请检查 IMAGE_BASE_URL、IMAGE_API_KEY、IMAGE_MODEL。")
 p=await prompt(req)
 try:
  payload={"model":c["image"],"prompt":p["positive"],"image_size":"1024x1024","num_inference_steps":20,"guidance_scale":7.5}
  async with httpx.AsyncClient(timeout=240) as client:
   r=await client.post(c["image_base"]+"/images/generations",headers={"Authorization":"Bearer "+c["image_key"],"Content-Type":"application/json"},json=payload)
   r.raise_for_status()
  data=r.json()
  items=data.get("images") or data.get("data") or []
  item=items[0] if items else {}
  return {"mode":"ai","url":item.get("url"),"b64_json":item.get("b64_json"),"seed":data.get("seed"),"prompt":p}
 except httpx.HTTPStatusError as e:
  detail=e.response.text[:400]
  raise HTTPException(e.response.status_code,"SiliconFlow 图像生成接口返回错误："+detail)
 except Exception as e:
  raise HTTPException(502,"图像生成失败："+str(e)[:240])
@app.get("/")
async def index(): return FileResponse(STATIC/"index.html")
@app.get("/manifest.webmanifest")
async def manifest(): return FileResponse(STATIC/"manifest.webmanifest",media_type="application/manifest+json")
@app.get("/sw.js")
async def sw(): return FileResponse(STATIC/"sw.js",media_type="application/javascript")
