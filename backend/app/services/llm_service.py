import json
import re
from typing import Optional, List, Dict, Any
from loguru import logger

from app.config.settings import settings
from app.models.schemas import ParsedInstruction, EditOperation, TaskType


class LLMService:
    def __init__(self):
        self.provider = settings.LLM_PROVIDER
        self.api_key = settings.OPENAI_API_KEY
        self.model = settings.OPENAI_MODEL
        
    async def parse_instruction(
        self,
        raw_instruction: str,
        image_context: Optional[Dict[str, Any]] = None
    ) -> ParsedInstruction:
        logger.info(f"Parsing instruction: {raw_instruction}")
        
        if self.provider == "openai" and self.api_key:
            return await self._parse_with_openai(raw_instruction, image_context)
        else:
            return self._parse_with_rules(raw_instruction, image_context)
    
    async def _parse_with_openai(
        self,
        raw_instruction: str,
        image_context: Optional[Dict[str, Any]] = None
    ) -> ParsedInstruction:
        try:
            import openai
            
            client = openai.AsyncOpenAI(api_key=self.api_key)
            
            system_prompt = self._build_system_prompt()
            user_prompt = self._build_user_prompt(raw_instruction, image_context)
            
            response = await client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1,
                max_tokens=1000
            )
            
            response_text = response.choices[0].message.content
            logger.info(f"LLM response: {response_text}")
            
            parsed = self._parse_llm_response(response_text, raw_instruction)
            return parsed
            
        except ImportError:
            logger.warning("OpenAI library not installed, falling back to rule-based parsing")
            return self._parse_with_rules(raw_instruction, image_context)
        except Exception as e:
            logger.error(f"Error using OpenAI API: {e}, falling back to rule-based parsing")
            return self._parse_with_rules(raw_instruction, image_context)
    
    def _build_system_prompt(self) -> str:
        return """你是一个专业的图像编辑指令解析专家。你的任务是将用户的自然语言描述转换为结构化的图像编辑操作。

可用的操作类型（TaskType）：
- global_adjustment: 全局调整（如亮度、对比度、色彩、风格转换等）
- local_edit: 局部编辑（如修改特定区域、添加/删除元素等）
- style_transfer: 风格转换（如油画风格、卡通风格等）
- inpainting: 图像修复/填充（如移除物体、填补空缺）
- outpainting: 图像扩展（如扩展画布、添加背景）
- upscaling: 图像放大/超分辨率
- denoising: 降噪/画质优化

请将用户的指令解析为JSON格式，包含以下字段：
{
    "global_operations": [
        {
            "type": "操作类型",
            "description": "操作描述",
            "priority": 优先级数字1-10,
            "parameters": {
                "prompt": "生成用的提示词",
                "negative_prompt": "负面提示词（可选）",
                "strength": 0-1之间的数值
            }
        }
    ],
    "local_operations": [
        {
            "type": "操作类型",
            "description": "操作描述",
            "priority": 优先级数字1-10,
            "parameters": {
                "prompt": "生成用的提示词",
                "target_region": "目标区域描述"
            },
            "region": {
                "description": "需要用户选择的区域描述"
            }
        }
    ],
    "requires_mask": 是否需要用户提供遮罩,
    "estimated_time": 预计时间（秒）,
    "confidence": 解析置信度0-1
}

注意：
1. 如果用户描述模糊或不明确，请返回多个可能的操作选项
2. 优先级表示执行顺序，数字越大优先级越高
3. 对于需要精确区域选择的操作，标记 requires_mask: true 并在 region 中描述
4. 尽量使用英文提示词（prompt）用于模型生成，因为扩散模型对英文效果更好
"""
    
    def _build_user_prompt(
        self,
        raw_instruction: str,
        image_context: Optional[Dict[str, Any]] = None
    ) -> str:
        context_info = ""
        if image_context:
            if "width" in image_context and "height" in image_context:
                context_info += f"\n图像尺寸: {image_context['width']}x{image_context['height']}"
        
        return f"""请解析以下图像编辑指令：

用户指令："{raw_instruction}"
{context_info}

请返回JSON格式的解析结果，不要有任何额外文字。"""
    
    def _parse_llm_response(
        self,
        response_text: str,
        raw_instruction: str
    ) -> ParsedInstruction:
        try:
            json_match = re.search(r'\{[\s\S]*\}', response_text)
            if json_match:
                json_str = json_match.group()
                data = json.loads(json_str)
            else:
                data = json.loads(response_text)
            
            global_ops = []
            for op_data in data.get("global_operations", []):
                try:
                    task_type = TaskType(op_data.get("type", "global_adjustment"))
                except ValueError:
                    task_type = TaskType.GLOBAL_ADJUSTMENT
                
                op = EditOperation(
                    id=f"op_{len(global_ops)}",
                    type=task_type,
                    description=op_data.get("description", ""),
                    priority=op_data.get("priority", 5),
                    parameters=op_data.get("parameters", {})
                )
                global_ops.append(op)
            
            local_ops = []
            for op_data in data.get("local_operations", []):
                try:
                    task_type = TaskType(op_data.get("type", "local_edit"))
                except ValueError:
                    task_type = TaskType.LOCAL_EDIT
                
                op = EditOperation(
                    id=f"local_op_{len(local_ops)}",
                    type=task_type,
                    description=op_data.get("description", ""),
                    priority=op_data.get("priority", 5),
                    parameters=op_data.get("parameters", {}),
                    region=op_data.get("region")
                )
                local_ops.append(op)
            
            return ParsedInstruction(
                raw_instruction=raw_instruction,
                global_operations=global_ops,
                local_operations=local_ops,
                requires_mask=data.get("requires_mask", False),
                estimated_time=data.get("estimated_time", 30),
                confidence=data.get("confidence", 0.8)
            )
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response as JSON: {e}")
            return self._parse_with_rules(raw_instruction, None)
    
    def _parse_with_rules(
        self,
        raw_instruction: str,
        image_context: Optional[Dict[str, Any]] = None
    ) -> ParsedInstruction:
        logger.info("Using rule-based instruction parsing")
        
        instruction_lower = raw_instruction.lower()
        global_ops = []
        local_ops = []
        requires_mask = False
        
        if "更亮" in instruction_lower or "亮度" in instruction_lower:
            global_ops.append(EditOperation(
                id="op_brightness",
                type=TaskType.GLOBAL_ADJUSTMENT,
                description="调整亮度",
                priority=5,
                parameters={"adjustment": "brightness", "value": 1.2}
            ))
        
        if "更暗" in instruction_lower:
            global_ops.append(EditOperation(
                id="op_brightness_down",
                type=TaskType.GLOBAL_ADJUSTMENT,
                description="降低亮度",
                priority=5,
                parameters={"adjustment": "brightness", "value": 0.8}
            ))
        
        if "对比度" in instruction_lower:
            global_ops.append(EditOperation(
                id="op_contrast",
                type=TaskType.GLOBAL_ADJUSTMENT,
                description="调整对比度",
                priority=5,
                parameters={"adjustment": "contrast", "value": 1.3}
            ))
        
        if "风格" in instruction_lower:
            style_translations = {
                "油画": "oil painting style",
                "水彩": "watercolor style",
                "卡通": "cartoon style, anime style",
                "像素": "pixel art style",
                "素描": "sketch style, pencil drawing",
                "赛博朋克": "cyberpunk style, neon lights",
                "复古": "vintage style, retro aesthetic",
            }
            
            for chinese, english in style_translations.items():
                if chinese in raw_instruction:
                    global_ops.append(EditOperation(
                        id="op_style",
                        type=TaskType.STYLE_TRANSFER,
                        description=f"转换为{chinese}风格",
                        priority=7,
                        parameters={
                            "prompt": english,
                            "strength": 0.7
                        }
                    ))
                    break
        
        if "添加" in instruction_lower or "加入" in instruction_lower or "放一个" in instruction_lower:
            prompt_parts = self._extract_object_prompt(raw_instruction)
            local_ops.append(EditOperation(
                id="op_add",
                type=TaskType.INPAINTING,
                description="添加元素",
                priority=8,
                parameters={"prompt": prompt_parts},
                region={"description": "请选择要添加元素的区域"}
            ))
            requires_mask = True
        
        if "删除" in instruction_lower or "移除" in instruction_lower or "去掉" in instruction_lower:
            local_ops.append(EditOperation(
                id="op_remove",
                type=TaskType.INPAINTING,
                description="移除物体",
                priority=8,
                parameters={"prompt": "remove object, fill with matching background"},
                region={"description": "请选择要删除的区域"}
            ))
            requires_mask = True
        
        if "替换" in instruction_lower or "换成" in instruction_lower or "改成" in instruction_lower:
            prompt_parts = self._extract_object_prompt(raw_instruction)
            local_ops.append(EditOperation(
                id="op_replace",
                type=TaskType.INPAINTING,
                description="替换区域内容",
                priority=8,
                parameters={"prompt": prompt_parts},
                region={"description": "请选择要替换的区域"}
            ))
            requires_mask = True
        
        if "放大" in instruction_lower or "清晰度" in instruction_lower or "更清晰" in instruction_lower:
            global_ops.append(EditOperation(
                id="op_upscale",
                type=TaskType.UPSCALING,
                description="图像放大/增强清晰度",
                priority=6,
                parameters={"scale": 2}
            ))
        
        if "降噪" in instruction_lower or "去掉噪点" in instruction_lower:
            global_ops.append(EditOperation(
                id="op_denoise",
                type=TaskType.DENOISING,
                description="图像降噪",
                priority=5,
                parameters={"strength": 0.5}
            ))
        
        if "扩展" in instruction_lower or "拓宽" in instruction_lower:
            global_ops.append(EditOperation(
                id="op_outpaint",
                type=TaskType.OUTPAINTING,
                description="扩展图像",
                priority=7,
                parameters={"direction": "all", "pixels": 256}
            ))
        
        if "背景" in instruction_lower and ("换" in instruction_lower or "改" in instruction_lower):
            local_ops.append(EditOperation(
                id="op_background",
                type=TaskType.LOCAL_EDIT,
                description="更换背景",
                priority=7,
                parameters={"prompt": self._extract_background_prompt(raw_instruction)},
                region={"description": "请选择背景区域"}
            ))
            requires_mask = True
        
        if not global_ops and not local_ops:
            global_ops.append(EditOperation(
                id="op_default",
                type=TaskType.GLOBAL_ADJUSTMENT,
                description=raw_instruction,
                priority=5,
                parameters={"prompt": raw_instruction}
            ))
        
        return ParsedInstruction(
            raw_instruction=raw_instruction,
            global_operations=global_ops,
            local_operations=local_ops,
            requires_mask=requires_mask,
            estimated_time=len(global_ops) * 15 + len(local_ops) * 20,
            confidence=0.7
        )
    
    def _extract_object_prompt(self, instruction: str) -> str:
        translations = {
            "一只猫": "a cute cat",
            "狗": "a dog",
            "花": "beautiful flowers",
            "树": "green trees",
            "山": "mountains",
            "海": "ocean, sea",
            "天空": "blue sky",
            "云": "white clouds",
            "太阳": "sun",
            "月亮": "moon",
            "星星": "stars",
            "鸟": "bird, flying",
            "人": "person, human",
            "汽车": "car",
            "房子": "house, building",
        }
        
        for chinese, english in translations.items():
            if chinese in instruction:
                return english
        
        return instruction
    
    def _extract_background_prompt(self, instruction: str) -> str:
        bg_translations = {
            "海边": "beach, ocean waves, blue sea",
            "森林": "forest, green trees, nature",
            "城市": "cityscape, modern buildings, urban",
            "夜景": "night scene, city lights, dark sky",
            "日落": "sunset, orange sky, golden hour",
            "雪山": "snow mountain, winter landscape",
            "沙漠": "desert, sand dunes, clear sky",
            "太空": "space, stars, galaxy, nebula",
        }
        
        for chinese, english in bg_translations.items():
            if chinese in instruction:
                return english
        
        return "abstract background, professional, clean"
