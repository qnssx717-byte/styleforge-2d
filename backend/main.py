from __future__ import annotations
import io, json
from pathlib import Path
from typing import Any
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "frontend"
app = FastAPI(title="StyleForge 2D", version="2.0.0")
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

def chatgpt_analysis_prompt(filename: str, size: tuple[int,int], preset: str) -> str:
    dimensions = "\n".join(f"{i+1}. {name}（{key}）：{guide}" for i,(key,name,guide) in enumerate(DIMENSIONS))
    return f"""你是 StyleForge 2D 的专业动画美术分析师。请直接观察我上传的参考图，进行完整、证据驱动的二维动画画风分析。文件：{filename}；图片尺寸：{size[0]}×{size[1]}；分析参照方向：{PRESETS.get(preset, PRESETS['ink-wuxia'])['name']}（仅作分类参考，不要强行套用）。
严格遵守：只写图像中可观察到的内容；无法确认的内容明确标记“不确定”；不要用泛化模板替代真实观察；区分客观观察与改进建议。完整分析十个维度：
{dimensions}
输出必须是一个纯 JSON 对象，不要 Markdown 代码围栏。字段：style_name（简短风格名）、summary（整体总结）、palette（3-8个准确的HEX色值）、dimensions（十项数组，每项含 key、label、score 0到1、observation、recommendation）、style_rules（对象，含 linework、character_design、color_system、lighting、material_texture、background、effects、action、composition、detail_density）、prompt_positive、prompt_negative、next_steps（字符串数组）。"""

@app.get("/api/health")
async def health():
    return {"status":"ok","app":"StyleForge 2D","version":"2.0.0","mode":"chatgpt-collaboration"}
@app.get("/api/config")
async def config():
    return {"mode":"chatgpt-collaboration","provider":"ChatGPT (manual handoff)","dimensions":[{"key":k,"label":n,"guide":g} for k,n,g in DIMENSIONS],"presets":PRESETS,"external_ai_api_required":False}

@app.post("/api/analyze")
async def analyze(image: UploadFile=File(...), preset: str=Form("ink-wuxia")):
    raw=await image.read()
    if len(raw)>15*1024*1024: raise HTTPException(413,"图片不能超过15MB")
    try:
        im=Image.open(io.BytesIO(raw)); size=im.size
    except Exception:
        raise HTTPException(400,"无法读取图片，请上传PNG/JPG/WebP")
    return {"mode":"chatgpt-handoff","filename":image.filename or "reference-image","image_size":{"width":size[0],"height":size[1]},"handoff_prompt":chatgpt_analysis_prompt(image.filename or "reference-image",size,preset)}

@app.post("/api/import-analysis")
async def import_analysis(payload: dict[str, Any]):
    if not isinstance(payload,dict) or not payload.get("style_name"):
        raise HTTPException(400,"分析结果格式不正确：缺少 style_name")
    dims=payload.get("dimensions",[])
    if not isinstance(dims,list): raise HTTPException(400,"dimensions 必须是数组")
    return {"ok":True,"analysis":payload}

@app.post("/api/prompt")
async def prompt(req: StyleRequest):
    p=req.profile
    palette=", ".join(p.get("palette",[]))
    positive=f"{p.get('style_name','2D动画风格')}；线条：{p.get('linework',p.get('style_rules',{}).get('linework','清晰且有节奏的手绘线条'))}；人物造型：{p.get('character_design',p.get('style_rules',{}).get('character_design','比例统一、剪影明确'))}；色彩：{p.get('color_system',p.get('style_rules',{}).get('color_system','主辅色关系清晰'))}；光影：{p.get('lighting',p.get('style_rules',{}).get('lighting','统一光源与阴影逻辑'))}；材质：{p.get('material_texture',p.get('style_rules',{}).get('material_texture','材质区分清楚'))}；背景：{p.get('background',p.get('style_rules',{}).get('background','背景层次明确'))}；特效：{p.get('effects',p.get('style_rules',{}).get('effects','特效服从动作'))}；动作：{p.get('action',p.get('style_rules',{}).get('action','动作重心明确'))}；构图：{p.get('composition',p.get('style_rules',{}).get('composition','主体清晰'))}；细节：{p.get('detail_density',p.get('style_rules',{}).get('detail_density','重点细节突出'))}；色板：{palette}。主体：{req.subject}；动作：{req.action}；场景：{req.scene}。保持角色身份、五官特征、服装结构、肢体数量和解剖关系稳定。{req.extra}".strip()
    negative="低清晰度，模糊，结构漂移，角色身份改变，五官泛化，服装细节丢失，错误透视，肢体畸形，多余手指，多余肢体，断裂关节，文字水印，随机装饰，塑料质感，游戏CG感（除非明确要求）"
    return {"positive":positive,"negative":negative,"combined":positive+"\n\nNegative prompt: "+negative,"mode":"chatgpt-handoff"}

@app.post("/api/generate")
async def generate(req: StyleRequest):
    # This endpoint intentionally prepares a prompt only; image generation happens in ChatGPT.
    return await prompt(req)

@app.get("/")
async def index(): return FileResponse(STATIC/"index.html")
@app.get("/manifest.webmanifest")
async def manifest(): return FileResponse(STATIC/"manifest.webmanifest",media_type="application/manifest+json")
@app.get("/sw.js")
async def sw(): return FileResponse(STATIC/"sw.js",media_type="application/javascript")
